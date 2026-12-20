from decimal import Decimal as D

import pytest
from django.db import DatabaseError, transaction
from django.urls import reverse

from apps.estoque import servicos as estoque
from apps.receitas import servicos
from apps.receitas.models import ItemReceita, Receita


def criar(fa, nome, tipo="produto", rendimento=100, perda=0, unidade=None):
    with fa.ctx():
        return servicos.criar_receita(nome, tipo, unidade or ("un" if tipo == "produto" else "g"), D(rendimento), D(perda))


def item(fa, receita, alvo, qtd):
    """Adiciona item direto pelo modelo: alvo é Ingrediente ou Receita."""
    with fa.ctx():
        r = Receita.objects.get(pk=receita.pk)
        campo = "sub_receita" if isinstance(alvo, Receita) else "ingrediente"
        ItemReceita.objects.create(versao=r.versao_atual, **{campo: alvo}, quantidade=D(qtd))


@pytest.fixture
def coxinha(fa):
    """Coxinha = 2 kg de massa (sub-receita de 10 kg) + 3 kg de frango desfiado (60% do cru)."""
    farinha, leite = fa.ingrediente("Farinha"), fa.ingrediente("Leite", "ml")
    cru = fa.ingrediente("Frango cru")
    des = fa.ingrediente("Frango desfiado", origem=cru, rendimento_preparo=D("0.6"))
    massa = criar(fa, "Massa", "sub", rendimento=10000)
    item(fa, massa, farinha, 6000)
    item(fa, massa, leite, 4000)
    cox = criar(fa, "Coxinha", rendimento=100, perda="0.05")
    with fa.ctx():
        massa = Receita.objects.get(pk=massa.pk)
    item(fa, cox, massa, 2000)
    item(fa, cox, des, 3000)
    return dict(cox=cox, massa=massa, farinha=farinha, leite=leite, cru=cru, des=des)


def test_consumo_abre_sub_receita_e_converte_preparado_em_cru(fa, coxinha):
    with fa.ctx():
        cox = Receita.objects.select_related("versao_atual").get(pk=coxinha["cox"].pk)
        consumo = servicos.consumo_por_lote(cox)
    assert consumo == {
        coxinha["farinha"].pk: D(1200),   # 2000/10000 * 6000
        coxinha["leite"].pk: D(800),
        coxinha["cru"].pk: D(5000),       # 3000 desfiado / 0,6
    }


def test_custo_por_unidade(fa, coxinha):
    with fa.ctx():
        estoque.registrar_compra(coxinha["farinha"], D(1000), fa.dono, custo_total=D(5))   # 0,005
        estoque.registrar_compra(coxinha["leite"], D(1000), fa.dono, custo_total=D(4))     # 0,004
        cox = Receita.objects.select_related("versao_atual").get(pk=coxinha["cox"].pk)
        c = servicos.custo(cox)
        assert not c["completo"] and c["por_unidade"] is None  # falta custo do frango
        estoque.registrar_compra(coxinha["cru"], D(1000), fa.dono, custo_total=D(10))      # 0,01
        c = servicos.custo(cox)
    # 1200*0,005 + 800*0,004 + 5000*0,01 = 6 + 3,2 + 50 = 59,2 ; 100*(1-0,05) = 95 boas
    assert c["completo"] and c["lote"] == D("59.2")
    assert round(c["por_unidade"], 4) == round(D("59.2") / 95, 4)


def test_ciclo_e_recusado(fa):
    a, b = criar(fa, "A", "sub"), criar(fa, "B", "sub")
    item(fa, a, _get(fa, b), 100)
    with fa.ctx():
        a_, b_ = Receita.objects.get(pk=a.pk), Receita.objects.get(pk=b.pk)
        assert servicos.existe_ciclo(b_, a_) is True      # B->A fecharia o ciclo A->B->A
        assert servicos.existe_ciclo(a_, b_) is False     # A->B já existe, não é ciclo novo


def _get(fa, r):
    with fa.ctx():
        return Receita.objects.get(pk=r.pk)


def test_ciclo_pela_tela(client, fa):
    a, b = criar(fa, "A", "sub"), criar(fa, "B", "sub")
    item(fa, a, _get(fa, b), 100)
    client.force_login(fa.dono)
    r = client.post(reverse("receitas:adicionar_item", args=[b.pk]),
                    {"item": f"r{a.pk}", "quantidade": "100", "unidade": "g"}, follow=True)
    assert "ciclo" in r.content.decode()
    with fa.ctx():
        assert ItemReceita.objects.filter(versao__receita=b).count() == 0


def test_receita_nao_pode_ser_sub_dela_mesma(client, fa):
    a = criar(fa, "A", "sub")
    client.force_login(fa.dono)
    r = client.get(reverse("receitas:detalhe", args=[a.pk]))
    assert f'value="r{a.pk}"' not in r.content.decode()  # nem aparece como opção


def test_nova_versao_copia_e_preserva_a_antiga(fa, coxinha):
    with fa.ctx():
        cox = Receita.objects.select_related("versao_atual").get(pk=coxinha["cox"].pk)
        antiga = cox.versao_atual
        nova = servicos.nova_versao(cox)
        cox.refresh_from_db()
        assert nova.numero == 2 and cox.versao_atual_id == nova.pk
        assert nova.itens.count() == 2 and antiga.itens.count() == 2
        nova.itens.first().delete()
        assert antiga.itens.count() == 2  # a versão 1 não muda


def test_fluxo_completo_pela_tela(client, fa):
    farinha = fa.ingrediente("Farinha")
    client.force_login(fa.dono)
    r = client.post(reverse("receitas:criar"), {
        "nome": "Pastel", "tipo": "produto", "unidade": "un", "rendimento": "50", "perda_percentual": "4"})
    assert r.status_code == 302
    with fa.ctx():
        pastel = Receita.objects.get(nome="Pastel")
    r = client.post(reverse("receitas:adicionar_item", args=[pastel.pk]),
                    {"item": f"i{farinha.pk}", "quantidade": "1.5", "unidade": "kg"}, follow=True)
    html = r.content.decode()
    assert "1,5 kg" in html and "Pastel" in html
    # repetir o ingrediente atualiza a quantidade, não duplica
    client.post(reverse("receitas:adicionar_item", args=[pastel.pk]),
                {"item": f"i{farinha.pk}", "quantidade": "2", "unidade": "kg"})
    with fa.ctx():
        itens = list(ItemReceita.objects.filter(versao__receita=pastel))
        assert len(itens) == 1 and itens[0].quantidade == 2000
    assert client.post(reverse("receitas:remover_item", args=[pastel.pk, itens[0].pk])).status_code == 302
    assert client.post(reverse("receitas:excluir", args=[pastel.pk])).status_code == 302
    with fa.ctx():
        assert not Receita.objects.filter(pk=pastel.pk).exists()


def test_sub_receita_usada_nao_pode_ser_excluida(client, fa, coxinha):
    client.force_login(fa.dono)
    r = client.post(reverse("receitas:excluir", args=[coxinha["massa"].pk]), follow=True)
    assert "sub-receita em outra" in r.content.decode()
    with fa.ctx():
        assert Receita.objects.filter(pk=coxinha["massa"].pk).exists()


def test_produto_final_so_rende_em_unidades(client, fa):
    client.force_login(fa.dono)
    r = client.post(reverse("receitas:criar"), {
        "nome": "Errada", "tipo": "produto", "unidade": "g", "rendimento": "5", "perda_percentual": "0"})
    assert r.status_code == 200 and "unidades" in r.content.decode()


def test_funcionario_ve_receita_sem_custos_e_nao_edita(client, fa, coxinha):
    with fa.ctx():
        estoque.registrar_compra(coxinha["farinha"], D(1000), fa.dono, custo_total=D(5))
    client.force_login(fa.func)
    html = client.get(reverse("receitas:detalhe", args=[coxinha["cox"].pk])).content.decode()
    assert "Coxinha" in html and "Custo do lote" not in html and "Adicionar ingrediente" not in html
    lista = client.get(reverse("receitas:lista")).content.decode()
    assert "custo R$" not in lista and "+ Nova" not in lista
    assert client.get(reverse("receitas:criar")).status_code == 403
    assert client.post(reverse("receitas:adicionar_item", args=[coxinha["cox"].pk]), {}).status_code == 403
    assert client.post(reverse("receitas:excluir", args=[coxinha["cox"].pk])).status_code == 403


def test_receitas_isoladas_entre_empresas(client, fa, fb, coxinha):
    client.force_login(fb.dono)
    pk = coxinha["cox"].pk
    assert client.get(reverse("receitas:detalhe", args=[pk])).status_code == 404
    assert client.get(reverse("receitas:editar", args=[pk])).status_code == 404
    assert client.post(reverse("receitas:excluir", args=[pk])).status_code == 404
    assert client.post(reverse("receitas:adicionar_item", args=[pk]), {}).status_code == 404
    assert "Coxinha" not in client.get(reverse("receitas:lista")).content.decode()
    with fb.ctx():
        assert Receita.objects.count() == 0 and ItemReceita.objects.count() == 0


def test_rls_recusa_item_em_receita_de_outra_empresa(fa, fb, coxinha):
    with fa.ctx():
        versao_id = Receita.objects.get(pk=coxinha["cox"].pk).versao_atual_id
    with fb.ctx():
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            ItemReceita._base_manager.create(
                empresa_id=fa.id, versao_id=versao_id,
                ingrediente_id=coxinha["farinha"].pk, quantidade=D(1))


def test_constraints_do_banco(fa):
    r = criar(fa, "Tmp")
    with fa.ctx():
        v = Receita.objects.get(pk=r.pk).versao_atual
        with pytest.raises(DatabaseError), transaction.atomic():   # sem ingrediente nem sub
            ItemReceita.objects.create(versao=v, quantidade=D(1))
        with pytest.raises(DatabaseError), transaction.atomic():   # quantidade zero
            ItemReceita.objects.create(versao=v, ingrediente=fa.ingrediente("Z"), quantidade=D(0))
