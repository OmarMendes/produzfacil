"""Compra/contagem por embalagem, mínimo com unidade e trava da unidade base."""
from decimal import Decimal as D

from django.urls import reverse

from apps.estoque import servicos as estoque
from apps.ingredientes.models import EmbalagemCompra, Ingrediente
from apps.receitas.models import ItemReceita

from tests.fase2.conftest import Fabrica

from .conftest import fa, fb  # noqa: F401


def ing(f, nome):
    with f.ctx():
        return Ingrediente.objects.get(nome=nome)


def emb(f, nome_ing, nome_emb):
    with f.ctx():
        return EmbalagemCompra.objects.get(ingrediente__nome=nome_ing, nome=nome_emb)


# ---------- 1. compra e contagem por embalagem

def test_compra_de_3_sacos_vira_15_kg_e_custo_medio(client, fa):
    f = ing(fa, "Farinha de trigo")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.dono)
    r = client.post(reverse("estoque:compra"), {
        "ingrediente": f.pk, "quantidade": "3", "unidade": f"emb_{saco.pk}", "valor_total": "66"})
    assert r.status_code == 302
    with fa.ctx():
        f.refresh_from_db()
        assert estoque.saldo(f.pk) == 8000 + 15000
        # 8000 g a 0,0044 + 15000 g a 0,0044 (66/15000) => médio continua 0,0044
        assert f.custo_medio == D("0.0044")


def test_compra_aceita_fracao_de_embalagem(client, fa):
    f = ing(fa, "Farinha de trigo")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.dono)
    client.post(reverse("estoque:compra"), {"ingrediente": f.pk, "quantidade": "0.5", "unidade": f"emb_{saco.pk}"})
    with fa.ctx():
        assert estoque.saldo(f.pk) == 8000 + 2500


def test_contagem_em_embalagens(client, fa):
    f = ing(fa, "Farinha de trigo")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.dono)
    client.post(reverse("estoque:contagem"), {"ingrediente": f.pk, "quantidade": "2", "unidade": f"emb_{saco.pk}"})
    with fa.ctx():
        assert estoque.saldo(f.pk) == 10000


def test_embalagem_de_outro_ingrediente_e_recusada(client, fa):
    leite = ing(fa, "Leite")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.dono)
    r = client.post(reverse("estoque:compra"), {"ingrediente": leite.pk, "quantidade": "1", "unidade": f"emb_{saco.pk}"})
    assert r.status_code == 200 and "é de Farinha de trigo" in r.content.decode()
    with fa.ctx():
        assert estoque.saldo(leite.pk) == 5000


def test_embalagem_de_outra_empresa_nao_e_oferecida_nem_aceita(client, fa, fb):
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    outro = fb.ingrediente("Farinha")
    client.force_login(fb.dono)
    html = client.get(reverse("estoque:compra")).content.decode()
    assert "Saco 5 kg" not in html
    r = client.post(reverse("estoque:compra"), {"ingrediente": outro.pk, "quantidade": "1", "unidade": f"emb_{saco.pk}"})
    assert r.status_code == 200
    with fb.ctx():
        assert estoque.saldo(outro.pk) == 0


def test_tela_de_compra_lista_as_embalagens(client, fa):
    client.force_login(fa.dono)
    html = client.get(reverse("estoque:compra")).content.decode()
    assert "Saco 5 kg · Farinha de trigo" in html and "Embalagens" in html


def test_funcionario_compra_por_embalagem_sem_valor(client, fa):
    f = ing(fa, "Farinha de trigo")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.func)
    client.post(reverse("estoque:compra"), {"ingrediente": f.pk, "quantidade": "2", "unidade": f"emb_{saco.pk}"})
    with fa.ctx():
        assert estoque.saldo(f.pk) == 18000


# ---------- 2. estoque mínimo com unidade

def test_minimo_em_kg_e_gravado_em_gramas(client, fa):
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "Açúcar", "unidade_base": "g", "estoque_minimo": "2", "unidade_minimo": "kg"})
    assert r.status_code == 302
    with fa.ctx():
        assert Ingrediente.objects.get(nome="Açúcar").estoque_minimo == 2000


def test_minimo_sem_unidade_usa_a_base(client, fa):
    client.force_login(fa.dono)
    client.post(reverse("ingredientes:criar"), {"nome": "Sal", "unidade_base": "g", "estoque_minimo": "500"})
    client.post(reverse("ingredientes:criar"), {
        "nome": "Óleo", "unidade_base": "ml", "estoque_minimo": "3", "unidade_minimo": "l"})
    with fa.ctx():
        assert Ingrediente.objects.get(nome="Sal").estoque_minimo == 500
        assert Ingrediente.objects.get(nome="Óleo").estoque_minimo == 3000


def test_minimo_peso_em_ingrediente_de_volume_exige_densidade(client, fa):
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "Mel", "unidade_base": "ml", "estoque_minimo": "1", "unidade_minimo": "kg"})
    assert r.status_code == 200 and "densidade" in r.content.decode()
    r = client.post(reverse("ingredientes:criar"), {
        "nome": "Mel", "unidade_base": "ml", "estoque_minimo": "1", "unidade_minimo": "kg", "densidade": "1.4"})
    assert r.status_code == 302
    with fa.ctx():
        assert round(Ingrediente.objects.get(nome="Mel").estoque_minimo, 2) == D("714.29")  # 1000 g / 1,4


def test_edicao_mostra_o_minimo_na_unidade_mais_legivel(client, fa):
    f = ing(fa, "Farinha de trigo")
    with fa.ctx():
        Ingrediente.objects.filter(pk=f.pk).update(estoque_minimo=D(2500))
    client.force_login(fa.dono)
    form = client.get(reverse("ingredientes:editar", args=[f.pk])).context["form"]
    assert form.initial["estoque_minimo"] == D("2.5") and form.initial["unidade_minimo"] == "kg"
    # salvar sem mexer mantém o valor
    client.post(reverse("ingredientes:editar", args=[f.pk]), {
        "nome": "Farinha de trigo", "unidade_base": "g", "estoque_minimo": "2.5", "unidade_minimo": "kg"})
    with fa.ctx():
        assert Ingrediente.objects.get(pk=f.pk).estoque_minimo == 2500


def test_lista_mostra_o_minimo_legivel(client, fa):
    f = ing(fa, "Farinha de trigo")
    with fa.ctx():
        Ingrediente.objects.filter(pk=f.pk).update(estoque_minimo=D(2000))
    client.force_login(fa.dono)
    assert "mínimo 2 kg" in client.get(reverse("ingredientes:lista")).content.decode()


# ---------- 3. unidade base travada

def test_unidade_base_nao_muda_depois_de_haver_estoque(client, fa):
    f = ing(fa, "Farinha de trigo")  # tem movimentos, embalagem e receitas
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:editar", args=[f.pk]), {
        "nome": "Farinha de trigo", "unidade_base": "ml", "estoque_minimo": "0"})
    assert r.status_code == 302
    with fa.ctx():
        assert Ingrediente.objects.get(pk=f.pk).unidade_base == "g"   # o valor enviado foi ignorado
    html = client.get(reverse("ingredientes:editar", args=[f.pk])).content.decode()
    assert "Travada" in html and "disabled" in html


def test_cada_uso_trava_a_unidade(client, fa):
    """Qualquer um destes usos basta: movimento, item de receita, embalagem, preparado."""
    client.force_login(fa.dono)

    def travada(i):
        form = client.get(reverse("ingredientes:editar", args=[i.pk])).context["form"]
        return form.unidade_travada

    so_receita = fa.ingrediente("So receita", "g")
    so_embalagem = fa.ingrediente("So embalagem", "g")
    cru = fa.ingrediente("Cru", "g")
    livre = fa.ingrediente("Livre", "g")
    with fa.ctx():
        from apps.receitas.models import Receita
        ItemReceita.objects.create(versao=Receita.objects.get(nome="Risole").versao_atual, ingrediente=so_receita, quantidade=D(1))
        EmbalagemCompra.objects.create(ingrediente=so_embalagem, nome="Pote", tamanho=D(100))
        Ingrediente.objects.create(nome="Preparado", unidade_base="g", origem=cru, rendimento_preparo=D("0.5"))
    assert travada(so_receita) and travada(so_embalagem) and travada(cru)
    assert not travada(livre)


def test_ingrediente_sem_uso_pode_trocar_de_unidade(client, fa):
    livre = fa.ingrediente("Livre", "g")
    client.force_login(fa.dono)
    r = client.post(reverse("ingredientes:editar", args=[livre.pk]), {
        "nome": "Livre", "unidade_base": "ml", "estoque_minimo": "0"})
    assert r.status_code == 302
    with fa.ctx():
        assert Ingrediente.objects.get(pk=livre.pk).unidade_base == "ml"


def test_quantidades_convertidas_sao_arredondadas_em_3_casas(client, fa):
    """0,333 de saco de 5 kg = 1665 g: o resultado fica com no máximo 3 casas, como a coluna do banco."""
    f = ing(fa, "Farinha de trigo")
    saco = emb(fa, "Farinha de trigo", "Saco 5 kg")
    client.force_login(fa.dono)
    client.post(reverse("estoque:compra"), {"ingrediente": f.pk, "quantidade": "0.333", "unidade": f"emb_{saco.pk}"})
    with fa.ctx():
        ultimo = f.movimentos.first().quantidade
        assert ultimo == D("1665.000") and ultimo == ultimo.quantize(D("0.001"))
