import pytest

from apps.ingredientes.models import Ingrediente
from apps.receitas.models import Receita
from apps.simulador import exemplo
from apps.simulador import servicos as sim
from tests.fase2.conftest import Fabrica


@pytest.fixture
def fa(db):
    f = Fabrica("a")
    with f.ctx():
        exemplo.carregar(f.dono)
    return f


@pytest.fixture
def fb(db):
    return Fabrica("b")


def rid(fabrica, nome):
    with fabrica.ctx():
        return Receita.objects.get(nome=nome).pk


def calcular(fabrica, **params):
    """Roda o simulador como o dono da fábrica. params: q_coxinha=500 etc. (nomes curtos)."""
    dados = {}
    for k, v in params.items():
        if k.startswith(("q_", "p_")):
            nome = {"coxinha": "Coxinha de frango", "risole": "Risole"}[k[2:]]
            dados[f"{k[0]}_{rid(fabrica, nome)}"] = str(v)
        else:
            dados[k] = v
    with fabrica.ctx():
        return sim.calcular(dados, sim.produtos_simulaveis())


def faltas(resultado):
    return {f["ing"].nome: f["texto"] for f in resultado["simulacao"]["faltas"]}


def ajustar_ingrediente(fabrica, nome, **campos):
    with fabrica.ctx():
        Ingrediente.objects.filter(nome=nome).update(**campos)
