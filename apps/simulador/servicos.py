"""Simulador: liga estoque e receitas ao motor. Não grava nada: simular nunca baixa estoque."""
from dataclasses import dataclass
from decimal import Decimal

from apps.estoque.servicos import saldos
from apps.ingredientes.models import Ingrediente
from apps.ingredientes.unidades import exibir
from apps.receitas.models import Receita
from apps.receitas.servicos import consumo_por_lote
from motor import (
    Produto, compra, falta, lotes_da_meta, lotes_possiveis, plano_por_prioridade,
    plano_proporcional, unidades_boas,
)

ZERO = Decimal(0)


@dataclass
class Pedido:
    receita: Receita
    meta: int
    prioridade: int | None = None


@dataclass
class Opcoes:
    sem_perda: bool = False
    sem_minimo: bool = False


def produtos_simulaveis():
    """Produtos finais com pelo menos um item."""
    return [
        r for r in Receita.objects.filter(tipo=Receita.Tipo.PRODUTO).select_related("versao_atual")
        .prefetch_related("versao_atual__itens")
        if r.versao_atual and r.versao_atual.itens.all()
    ]


def ler_parametros(dados, receitas):
    """Lê ?q_<id>=meta&p_<id>=prioridade&sem_perda=1&sem_minimo=1. Valores inválidos viram vazio."""
    def inteiro(txt):
        try:
            n = int(Decimal(str(txt).strip().replace(",", ".")))
        except Exception:
            return None
        return n if n >= 0 else None

    pedidos = []
    for r in receitas:
        meta = inteiro(dados.get(f"q_{r.pk}", ""))
        if meta:
            pedidos.append(Pedido(r, meta, inteiro(dados.get(f"p_{r.pk}", ""))))
    opcoes = Opcoes(sem_perda=bool(dados.get("sem_perda")), sem_minimo=bool(dados.get("sem_minimo")))
    return pedidos, opcoes


def _perda(versao, opcoes):
    return ZERO if opcoes.sem_perda else versao.perda


def capacidades(receitas, opcoes, disp):
    """Quanto dá para produzir com o estoque, por produto (estoque mínimo não entra: D5)."""
    saida = []
    for r in receitas:
        v = r.versao_atual
        consumo = consumo_por_lote(r)
        cap = lotes_possiveis(consumo, disp)
        nome = Ingrediente.objects.get(pk=cap.limitante).nome if cap.limitante else None
        saida.append({
            "receita": r, "lotes": cap.lotes, "limitante": nome,
            "unidades": unidades_boas(cap.lotes, v.rendimento, _perda(v, opcoes)),
            "unidades_sem_perda": unidades_boas(cap.lotes, v.rendimento, ZERO),
            "perda_pct": (v.perda * 100).normalize(),
        })
    return saida


def _plano_para_tela(plano, itens):
    return {
        "fator": plano.fator,
        "linhas": [
            {
                "receita": i["receita"], "lotes": plano.lotes[str(i["receita"].pk)], "lotes_desejados": i["lotes"],
                "unidades": unidades_boas(plano.lotes[str(i["receita"].pk)], i["rendimento"], i["perda"]),
                "meta": i["meta"],
            }
            for i in itens
        ],
    }


def simular(pedidos, opcoes, disp):
    """Resultado do que o usuário quer produzir: necessário, faltas, compra e saídas quando falta insumo."""
    ordenados = sorted(pedidos, key=lambda p: (p.prioridade is None, p.prioridade or 0, p.receita.nome))
    itens = []
    for p in ordenados:
        v = p.receita.versao_atual
        perda = _perda(v, opcoes)
        itens.append({
            "receita": p.receita, "meta": p.meta, "rendimento": v.rendimento, "perda": perda,
            "consumo": consumo_por_lote(p.receita),
            "lotes": lotes_da_meta(p.meta, v.rendimento, perda),
        })
    total: dict[int, Decimal] = {}
    for i in itens:
        for ing, q in i["consumo"].items():
            total[ing] = total.get(ing, ZERO) + q * i["lotes"]
    ingredientes = {x.pk: x for x in Ingrediente.objects.filter(pk__in=total)}
    minimo = {pk: x.estoque_minimo for pk, x in ingredientes.items()}
    faltas = {k: v for k, v in falta(total, 1, disp).items() if v > 0}
    a_comprar = {k: v for k, v in compra(total, 1, disp, minimo, not opcoes.sem_minimo).items() if v > 0}
    resultado = {
        "itens": itens, "ingredientes": ingredientes, "necessario": total, "tudo_ok": not faltas,
        "faltas": [
            {"ing": ingredientes[k], "texto": exibir(v, ingredientes[k].unidade_base)}
            for k, v in sorted(faltas.items(), key=lambda kv: ingredientes[kv[0]].nome)
        ],
        "a_comprar": a_comprar, "planos": None,
    }
    if faltas:
        produtos = [Produto(str(i["receita"].pk), i["consumo"], i["lotes"]) for i in itens]
        resultado["planos"] = {
            "prioridade": _plano_para_tela(plano_por_prioridade(produtos, disp), itens),
            "proporcional": _plano_para_tela(plano_proporcional(produtos, disp), itens),
            "sobras": _plano_para_tela(plano_proporcional(produtos, disp, aproveitar_sobras=True), itens),
        }
    return resultado


def calcular(dados, receitas):
    """Ponto único usado pelas telas de simulador e de compras."""
    disp = {k: v for k, v in saldos().items()}
    pedidos, opcoes = ler_parametros(dados, receitas)
    return {
        "opcoes": opcoes,
        "capacidades": capacidades(receitas, opcoes, disp),
        "simulacao": simular(pedidos, opcoes, disp) if pedidos else None,
    }
