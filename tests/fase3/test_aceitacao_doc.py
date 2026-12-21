"""Testes de aceitação do documento (seção 9) com a coxinha do documento carregada no banco."""
from decimal import Decimal as D

from django.urls import reverse

from apps.estoque.models import MovimentoEstoque
from apps.estoque.servicos import saldos
from apps.receitas.models import Receita
from apps.receitas import servicos as rec

from .conftest import ajustar_ingrediente, calcular, faltas, rid


def cap(resultado, nome):
    return next(c for c in resultado["capacidades"] if c["receita"].nome == nome)


def test_capacidade_de_coxinha_sem_perda_300_limitada_pelo_frango(fa):
    c = cap(calcular(fa, sem_perda="1"), "Coxinha de frango")
    assert c["unidades"] == 300 and c["limitante"] == "Frango desfiado" and c["lotes"] == 3


def test_capacidade_de_coxinha_com_5_por_cento_de_perda_285(fa):
    c = cap(calcular(fa), "Coxinha de frango")
    assert c["unidades"] == 285 and c["unidades_sem_perda"] == 300


def test_meta_500_sem_perda_faltam_2kg_6kg_e_1kg(fa):
    r = calcular(fa, q_coxinha=500, sem_perda="1")
    assert r["simulacao"]["itens"][0]["lotes"] == 5
    assert faltas(r) == {"Farinha de trigo": "2 kg", "Frango desfiado": "6 kg", "Farinha de rosca": "1 kg"}


def test_meta_500_com_5_por_cento_de_perda_6_lotes(fa):
    r = calcular(fa, q_coxinha=500)
    assert r["simulacao"]["itens"][0]["lotes"] == 6
    assert faltas(r) == {
        "Farinha de trigo": "4 kg", "Frango desfiado": "9 kg", "Leite": "1 L", "Farinha de rosca": "2 kg"}
    assert "Margarina" not in faltas(r)


def test_usuario_de_outra_empresa_nao_acessa_a_receita(client, fa, fb):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fb.dono)
    assert client.get(reverse("receitas:detalhe", args=[pk])).status_code == 404
    r = client.get(reverse("simulador:simulador"), {f"q_{pk}": "500"})
    assert "Coxinha" not in r.content.decode() and "Cadastre uma receita" in r.content.decode()
    r = client.get(reverse("compras:lista"), {f"q_{pk}": "500"})
    assert "Farinha" not in r.content.decode()


# ----- compras em embalagens (exemplo do documento: falta de 2 kg com saco de 5 kg = 1 saco)

def test_lista_de_compras_em_embalagens_com_custo(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "500"}).content.decode()
    for esperado in ("1 × Saco 5 kg", "9 × Pacote 1 kg", "1 × Caixa 1 L", "2 × Pacote 1 kg", "331,50"):
        assert esperado in html
    assert "Margarina" not in html.split("Total estimado")[0].split("<ul")[-1]


def test_compra_sem_perda_custa_222(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "500", "sem_perda": "1"}).content.decode()
    assert "1 × Saco 5 kg" in html and "6 × Pacote 1 kg" in html and "222,00" in html


def test_estoque_minimo_entra_na_compra_mas_nao_na_producao(client, fa):
    ajustar_ingrediente(fa, "Frango desfiado", estoque_minimo=D(500))
    r = calcular(fa, q_coxinha=500)
    assert faltas(r)["Frango desfiado"] == "9 kg"                      # produção ignora o mínimo (D5)
    assert cap(r, "Coxinha de frango")["unidades"] == 285              # capacidade também
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    com = client.get(reverse("compras:lista"), {f"q_{pk}": "500"}).content.decode()
    sem = client.get(reverse("compras:lista"), {f"q_{pk}": "500", "sem_minimo": "1"}).content.decode()
    assert "10 × Pacote 1 kg" in com and "9 × Pacote 1 kg" in sem


def test_whatsapp_dono_com_valores_e_funcionario_sem(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "500"}).content.decode()
    assert "https://wa.me/?text=" in html and "Total estimado: R$ 331,50" in html
    client.force_login(fa.func)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "500"}).content.decode()
    assert "1 × Saco 5 kg" in html and "R$" not in html and "Total estimado" not in html
    assert "wa.me" in html


def test_compras_sem_falta_diz_que_nada_a_comprar(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("compras:lista"), {f"q_{pk}": "100"}).content.decode()
    assert "Nada a comprar" in html


# ----- vários produtos (exemplo do documento: 300 coxinhas + 200 risoles, fator 0,8)

def lotes(plano):
    return {l["receita"].nome: l["lotes"] for l in plano["linhas"]}


def test_proporcional_300_coxinhas_e_200_risoles(fa):
    r = calcular(fa, q_coxinha=300, q_risole=200, sem_perda="1")
    planos = r["simulacao"]["planos"]
    assert planos["proporcional"]["fator"] == D("0.8")
    assert lotes(planos["proporcional"]) == {"Coxinha de frango": 2, "Risole": 1}
    prop = {l["receita"].nome: l["unidades"] for l in planos["proporcional"]["linhas"]}
    assert prop == {"Coxinha de frango": 200, "Risole": 100}            # 200 e 100, como no documento


def test_proporcional_aproveitando_sobras_e_prioridade(fa):
    planos = calcular(fa, q_coxinha=300, q_risole=200, sem_perda="1")["simulacao"]["planos"]
    assert lotes(planos["sobras"]) == {"Coxinha de frango": 3, "Risole": 1}
    assert lotes(planos["prioridade"]) == {"Coxinha de frango": 3, "Risole": 1}
    inverso = calcular(fa, q_coxinha=300, q_risole=200, p_risole=1, p_coxinha=2, sem_perda="1")
    assert lotes(inverso["simulacao"]["planos"]["prioridade"]) == {"Risole": 2, "Coxinha de frango": 2}


def test_tudo_cabe_nao_oferece_saidas(fa):
    r = calcular(fa, q_coxinha=100, q_risole=100)
    assert r["simulacao"]["tudo_ok"] and r["simulacao"]["planos"] is None


def test_simular_nao_baixa_estoque(fa):
    with fa.ctx():
        antes, n = saldos(), MovimentoEstoque.objects.count()
    calcular(fa, q_coxinha=500, q_risole=200)
    with fa.ctx():
        assert saldos() == antes and MovimentoEstoque.objects.count() == n


def test_valores_invalidos_sao_ignorados(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    for ruim in ("abc", "-5", "0", ""):
        r = client.get(reverse("simulador:simulador"), {f"q_{pk}": ruim})
        assert r.status_code == 200 and "Para a meta que você digitou" not in r.content.decode()


# ----- tela / HTMX

def test_htmx_devolve_so_o_resultado(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    cheia = client.get(reverse("simulador:simulador"), {f"q_{pk}": "500"})
    parcial = client.get(reverse("simulador:simulador"), {f"q_{pk}": "500"}, HTTP_HX_REQUEST="true")
    assert "<html" in cheia.content.decode() and "<html" not in parcial.content.decode()
    assert "Faltam insumos" in parcial.content.decode() and "Gerar lista de compras" in parcial.content.decode()


def test_tela_mostra_capacidade_e_planos(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("simulador:simulador"), {f"q_{pk}": "500"}).content.decode()
    assert "285" in html and "limitado por" in html and "Frango desfiado" in html
    assert "Por prioridade" in html and "Proporcional" in html


# ----- custo por unidade e preço sugerido

def test_custo_por_unidade_e_preco_sugerido_da_coxinha(fa):
    with fa.ctx():
        r = Receita.objects.select_related("versao_atual").get(nome="Coxinha de frango")
        c = rec.custo(r)
        p = rec.preco(r, c["por_unidade"])
    # lote: 2 kg farinha 8,80 + 3 kg frango 96,00 + 1 L leite 5,50 + margarina 4,50 + rosca 8,00 = 122,80; 95 boas
    assert c["completo"] and c["lote"] == D("122.8")
    assert round(c["por_unidade"], 4) == D("1.2926")
    assert round(p["sugerido"], 2) == D("2.15")   # margem de 40% sobre o preço (D12)


def test_tela_da_receita_mostra_custo_e_preco_so_para_o_dono(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    html = client.get(reverse("receitas:detalhe", args=[pk])).content.decode()
    assert "Custo do lote" in html and "2,15" in html and "margem de 40%" in html
    client.force_login(fa.func)
    html = client.get(reverse("receitas:detalhe", args=[pk])).content.decode()
    assert "Custo do lote" not in html and "2,15" not in html and "Preço sugerido" not in html


def test_margem_e_preco_atual_pela_tela(client, fa):
    pk = rid(fa, "Coxinha de frango")
    client.force_login(fa.dono)
    r = client.post(reverse("receitas:editar", args=[pk]), {
        "nome": "Coxinha de frango", "rendimento": "100", "perda_percentual": "5",
        "margem_percentual": "50", "preco_venda": "3.00"})
    assert r.status_code == 302
    html = client.get(reverse("receitas:detalhe", args=[pk])).content.decode()
    assert "margem de 50%" in html and "R$ 2,59" in html          # 1,2926 / 0,5
    assert "lucro de R$ 1,71" in html and "56,9% de margem" in html


def test_preco_sem_margem_pede_para_informar(fa):
    with fa.ctx():
        Receita.objects.filter(nome="Risole").update(margem_desejada=None)
        r = Receita.objects.select_related("versao_atual").get(nome="Risole")
        assert rec.preco(r, rec.custo(r)["por_unidade"])["sugerido"] is None
