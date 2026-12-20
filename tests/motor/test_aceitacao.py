"""Testes de aceitação do motor (docs/BUSINESS_RULES.md §12, T1-T14).

T5 (isolamento entre empresas) não pertence ao motor: depende de Django/RLS.
"""
from decimal import Decimal as D

import pytest

from motor import (
    CicloDeReceita,
    ConversaoAusente,
    Item,
    Produto,
    Receita,
    compra,
    converter,
    cru_necessario,
    embalagens,
    expandir,
    falta,
    lotes_da_meta,
    lotes_possiveis,
    plano_por_prioridade,
    plano_proporcional,
    preco_sugerido,
    unidades_boas,
)

# Receita ilustrativa: coxinha, lote de 100 unidades. Unidade base: g / ml.
COXINHA = {
    "farinha": D(2000),
    "frango": D(3000),
    "leite": D(1000),
    "margarina": D(300),
    "rosca": D(1000),
}
RISOLE = {
    "farinha": D(2000),
    "leite": D(1500),
    "margarina": D(200),
    "rosca": D(1000),
}
ESTOQUE = {
    "farinha": D(8000),
    "frango": D(9000),
    "leite": D(5000),
    "margarina": D(2000),
    "rosca": D(4000),
}
RENDIMENTO = D(100)


def test_t1_capacidade_sem_perda():
    r = lotes_possiveis(COXINHA, ESTOQUE)
    assert r.lotes == 3
    assert r.limitante == "frango"
    assert unidades_boas(r.lotes, RENDIMENTO, D(0)) == 300


def test_t2_capacidade_com_perda_5pct():
    r = lotes_possiveis(COXINHA, ESTOQUE)
    assert unidades_boas(r.lotes, RENDIMENTO, D("0.05")) == 285


def test_razoes_da_tabela_da_receita():
    r = lotes_possiveis(COXINHA, ESTOQUE)
    assert r.razoes["farinha"] == 4
    assert r.razoes["frango"] == 3
    assert r.razoes["leite"] == 5
    assert round(r.razoes["margarina"], 1) == D("6.7")
    assert r.razoes["rosca"] == 4


def test_t3_meta_500_sem_perda():
    lotes = lotes_da_meta(500, RENDIMENTO, D(0))
    assert lotes == 5
    assert falta(COXINHA, lotes, ESTOQUE) == {
        "farinha": D(2000),
        "frango": D(6000),
        "leite": D(0),
        "margarina": D(0),
        "rosca": D(1000),
    }


def test_t4_meta_500_com_perda_5pct():
    lotes = lotes_da_meta(500, RENDIMENTO, D("0.05"))
    assert lotes == 6
    assert falta(COXINHA, lotes, ESTOQUE) == {
        "farinha": D(4000),
        "frango": D(9000),
        "leite": D(1000),
        "margarina": D(0),
        "rosca": D(2000),
    }


def test_t6_embalagem():
    assert embalagens(D(2000), D(5000)) == 1
    assert embalagens(D(5000), D(5000)) == 1
    assert embalagens(D(5001), D(5000)) == 2
    assert embalagens(D(0), D(5000)) == 0


def test_t7_cru_para_preparado():
    assert cru_necessario(D(6000), D("0.6")) == D(10000)


def test_t8_estoque_minimo_producao_ignora_compra_soma():
    lotes = lotes_da_meta(500, RENDIMENTO, D("0.05"))
    minimo = {"farinha": D(1000)}
    assert falta(COXINHA, lotes, ESTOQUE)["farinha"] == 4000
    c = compra(COXINHA, lotes, ESTOQUE, minimo=minimo, repor_minimo=True)
    assert c["farinha"] == 5000
    c = compra(COXINHA, lotes, ESTOQUE, minimo=minimo, repor_minimo=False)
    assert c["farinha"] == 4000


def test_estoque_minimo_nao_afeta_capacidade():
    # D5: capacidade ignora o mínimo.
    assert lotes_possiveis(COXINHA, ESTOQUE).lotes == 3


@pytest.fixture
def produtos():
    return [
        Produto("coxinha", COXINHA, lotes_desejados=3),
        Produto("risole", RISOLE, lotes_desejados=2),
    ]


def test_t9_proporcional(produtos):
    plano = plano_proporcional(produtos, ESTOQUE)
    assert plano.fator == D("0.8")
    assert plano.lotes == {"coxinha": 2, "risole": 1}
    assert plano.lotes["coxinha"] * RENDIMENTO == 200
    assert plano.lotes["risole"] * RENDIMENTO == 100


def test_t10_proporcional_aproveitando_sobras(produtos):
    plano = plano_proporcional(produtos, ESTOQUE, aproveitar_sobras=True)
    assert plano.lotes == {"coxinha": 3, "risole": 1}


def test_t11_prioridade(produtos):
    plano = plano_por_prioridade(produtos, ESTOQUE)
    assert plano.lotes == {"coxinha": 3, "risole": 1}


def test_prioridade_inverte_com_a_ordem(produtos):
    plano = plano_por_prioridade(list(reversed(produtos)), ESTOQUE)
    # risole primeiro: 2 lotes (farinha 4, leite 3, rosca 2); coxinha: 2 lotes.
    assert plano.lotes == {"risole": 2, "coxinha": 2}


def test_multiproduto_sem_falta_atende_tudo():
    folgado = {k: v * 10 for k, v in ESTOQUE.items()}
    produtos = [Produto("coxinha", COXINHA, 3), Produto("risole", RISOLE, 2)]
    plano = plano_proporcional(produtos, folgado)
    assert plano.fator == 1
    assert plano.lotes == {"coxinha": 3, "risole": 2}


def test_t12_sub_receita_circular_e_recusada():
    receitas = {
        "massa": Receita(D(10), [Item("recheio", D(1), sub=True)]),
        "recheio": Receita(D(10), [Item("massa", D(1), sub=True)]),
    }
    with pytest.raises(CicloDeReceita):
        expandir("massa", receitas)


def test_t12b_auto_referencia_e_recusada():
    receitas = {"massa": Receita(D(10), [Item("massa", D(1), sub=True)])}
    with pytest.raises(CicloDeReceita):
        expandir("massa", receitas)


def test_sub_receita_expande_ate_ingredientes_basicos():
    # Massa rende 10 kg (10000 g) com 6 kg farinha e 4 L leite.
    # Coxinha usa 2 kg de massa por lote -> 20% da massa.
    receitas = {
        "massa": Receita(
            D(10000), [Item("farinha", D(6000)), Item("leite", D(4000))]
        ),
        "coxinha": Receita(
            D(100),
            [Item("massa", D(2000), sub=True), Item("frango", D(3000))],
        ),
    }
    assert expandir("coxinha", receitas) == {
        "farinha": D(1200),
        "leite": D(800),
        "frango": D(3000),
    }


def test_t13_peso_para_volume_sem_fator():
    with pytest.raises(ConversaoAusente):
        converter(D(1), "kg", "ml")


def test_conversoes_de_unidade():
    assert converter(D(2), "kg", "g") == 2000
    assert converter(D("1.5"), "l", "ml") == 1500
    assert converter(D(500), "g", "kg") == D("0.5")
    # peso -> volume só com densidade (g por ml)
    assert converter(D(1), "kg", "ml", densidade=D("0.5")) == D(2000)
    assert converter(D(1000), "ml", "g", densidade=D("0.5")) == D(500)


def test_unidade_desconhecida():
    with pytest.raises(ConversaoAusente):
        converter(D(1), "xicara", "g")


def test_t14_preco_sugerido_margem_sobre_o_preco():
    assert preco_sugerido(D("3.00"), D("0.40")) == D("5.00")
    with pytest.raises(ValueError):
        preco_sugerido(D("3.00"), D(1))
