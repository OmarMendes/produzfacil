from decimal import Decimal as D

import pytest
from django.db import DatabaseError, connection, transaction
from django.urls import reverse

from apps.empresas.contexto import contexto
from apps.estoque import servicos
from apps.estoque.models import MovimentoEstoque
from apps.ingredientes.models import Ingrediente


def test_compra_atualiza_saldo_e_custo_medio_movel(fa):
    farinha = fa.ingrediente("Farinha")
    with fa.ctx():
        servicos.registrar_compra(farinha, D(1000), fa.dono, custo_total=D(10))   # 0,01/g
        servicos.registrar_compra(farinha, D(1000), fa.dono, custo_total=D(20))   # 0,02/g
        farinha.refresh_from_db()
        assert servicos.saldo(farinha.pk) == 2000
        assert farinha.custo_medio == D("0.0150")


def test_custo_medio_considera_o_saldo_atual(fa):
    leite = fa.ingrediente("Leite", "ml")
    with fa.ctx():
        servicos.registrar_compra(leite, D(1000), fa.dono, custo_total=D(5))       # 0,005
        servicos.registrar_contagem(leite, D(500), fa.dono)                         # sobraram 500
        servicos.registrar_compra(leite, D(500), fa.dono, custo_total=D(5))        # 0,01
        leite.refresh_from_db()
        assert leite.custo_medio == D("0.0075")  # (500*0,005 + 500*0,01)/1000


def test_contagem_grava_a_diferenca_com_sinal(fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        servicos.registrar_compra(f, D(1000), fa.dono, custo_total=D(10))
        m = servicos.registrar_contagem(f, D(800), fa.dono)
        assert m.quantidade == -200 and m.tipo == "ajuste_inventario"
        assert servicos.saldo(f.pk) == 800
        assert servicos.registrar_contagem(f, D(800), fa.dono) is None  # sem diferença, sem movimento
        assert MovimentoEstoque.objects.count() == 2


def test_validacoes(fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        with pytest.raises(servicos.ErroEstoque):
            servicos.registrar_compra(f, D(0), fa.dono)
        with pytest.raises(servicos.ErroEstoque):
            servicos.registrar_contagem(f, D(-1), fa.dono)


def test_preparado_nao_tem_estoque(fa):
    cru = fa.ingrediente("Frango cru")
    des = fa.ingrediente("Frango desfiado", origem=cru, rendimento_preparo=D("0.6"))
    with fa.ctx():
        with pytest.raises(servicos.ErroEstoque):
            servicos.registrar_compra(des, D(1000), fa.dono)


def test_compra_sem_custo_fica_pendente_e_dono_completa(fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx(fa.func):
        m = servicos.registrar_compra(f, D(1000), fa.func)  # funcionário: sem valor
        assert m.custo_pendente
        f.refresh_from_db()
        assert f.custo_medio is None
    with fa.ctx():
        servicos.completar_custo(m, D(15))
        f.refresh_from_db()
        m.refresh_from_db()
        assert m.custo_unitario == D("0.0150") and f.custo_medio == D("0.0150")
        with pytest.raises(servicos.ErroEstoque):
            servicos.completar_custo(m, D(20))  # já tem custo


def test_movimento_e_imutavel_no_banco(fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        m = servicos.registrar_compra(f, D(1000), fa.dono, custo_total=D(10))
        with pytest.raises(DatabaseError, match="imutavel"), transaction.atomic():
            MovimentoEstoque._base_manager.filter(pk=m.pk).update(quantidade=1)
        with pytest.raises(DatabaseError, match="imutavel"), transaction.atomic():
            MovimentoEstoque._base_manager.filter(pk=m.pk).update(custo_unitario=D(1))  # já tinha custo
        with pytest.raises(DatabaseError, match="apagado"), transaction.atomic():
            MovimentoEstoque._base_manager.filter(pk=m.pk).delete()
        assert MovimentoEstoque.objects.get(pk=m.pk).quantidade == 1000


def test_so_o_custo_pode_ser_preenchido(fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        m = servicos.registrar_compra(f, D(1000), fa.dono)
        with pytest.raises(DatabaseError, match="imutavel"), transaction.atomic():
            MovimentoEstoque._base_manager.filter(pk=m.pk).update(custo_unitario=D(1), quantidade=5)


def test_ingrediente_com_movimento_nao_pode_ser_excluido(client, fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        servicos.registrar_compra(f, D(1000), fa.dono, custo_total=D(10))
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:excluir", args=[f.pk]), follow=True)
    assert "não pode ser excluído" in r.content.decode()
    with fa.ctx():
        assert Ingrediente.objects.filter(pk=f.pk).exists()


# ---------- telas

def test_dono_registra_compra_pela_tela(client, fa):
    f = fa.ingrediente("Farinha")
    client.force_login(fa.dono)
    r = client.post(reverse("estoque:compra"), {
        "ingrediente": f.pk, "quantidade": "2", "unidade": "kg", "valor_total": "30"})
    assert r.status_code == 302
    with fa.ctx():
        f.refresh_from_db()
        assert servicos.saldo(f.pk) == 2000 and f.custo_medio == D("0.0150")
    html = client.get(reverse("estoque:visao")).content.decode()
    assert "2 kg" in html and "0,0150" in html or "0.0150" in html


def test_funcionario_nao_ve_nem_informa_valores(client, fa):
    f = fa.ingrediente("Farinha")
    with fa.ctx():
        servicos.registrar_compra(f, D(1000), fa.dono, custo_total=D(10))
    client.force_login(fa.func)
    form = client.get(reverse("estoque:compra")).content.decode()
    assert "valor_total" not in form
    # mesmo mandando o campo na mão, o valor é ignorado
    client.post(reverse("estoque:compra"), {
        "ingrediente": f.pk, "quantidade": "500", "unidade": "g", "valor_total": "999"})
    visao = client.get(reverse("estoque:visao")).content.decode()
    hist = client.get(reverse("estoque:historico", args=[f.pk])).content.decode()
    assert "custo médio" not in visao and "0,0100" not in hist and "0.0100" not in hist
    with fa.ctx():
        ultimo = MovimentoEstoque.objects.first()
        assert ultimo.quantidade == 500 and ultimo.custo_unitario is None
    assert client.post(reverse("estoque:completar_custo", args=[ultimo.pk]), {"valor_total": "5"}).status_code == 403


def test_contagem_pela_tela_e_unidade_invalida(client, fa):
    f = fa.ingrediente("Farinha")
    client.force_login(fa.dono)
    r = client.post(reverse("estoque:contagem"), {"ingrediente": f.pk, "quantidade": "3", "unidade": "kg"})
    assert r.status_code == 302
    with fa.ctx():
        assert servicos.saldo(f.pk) == 3000
    r = client.post(reverse("estoque:contagem"), {"ingrediente": f.pk, "quantidade": "1", "unidade": "l"})
    assert r.status_code == 200 and "densidade" in r.content.decode()


def test_alerta_de_estoque_minimo(client, fa):
    fa.ingrediente("Farinha", estoque_minimo=D(5000))
    client.force_login(fa.dono)
    assert "acabando" in client.get(reverse("estoque:visao")).content.decode()


# ---------- isolamento

def test_estoque_isolado_entre_empresas(client, fa, fb):
    ia, ib = fa.ingrediente("Farinha"), fb.ingrediente("Farinha")
    with fa.ctx():
        servicos.registrar_compra(ia, D(1000), fa.dono, custo_total=D(10))
    with fb.ctx():
        assert servicos.saldos() == {} and servicos.saldo(ib.pk) == 0
        assert MovimentoEstoque.objects.count() == 0
    client.force_login(fb.dono)
    assert client.get(reverse("estoque:historico", args=[ia.pk])).status_code == 404
    r = client.post(reverse("estoque:compra"), {"ingrediente": ia.pk, "quantidade": "1", "unidade": "kg"})
    assert r.status_code == 200  # ingrediente de outra empresa não está nas opções
    with fa.ctx():
        assert servicos.saldo(ia.pk) == 1000


def test_banco_recusa_movimento_em_ingrediente_de_outra_empresa_via_rls(fa, fb):
    ia = fa.ingrediente("Farinha")
    with fb.ctx():
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            MovimentoEstoque._base_manager.create(
                empresa_id=fa.id, ingrediente_id=ia.pk, tipo="compra", quantidade=D(1), criado_por=fb.dono)
