"""Plano de produção com vários produtos (BUSINESS_RULES §8)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Mapping

Quantidades = Mapping[str, Decimal]


@dataclass(frozen=True)
class Produto:
    nome: str
    consumo_por_lote: Quantidades
    lotes_desejados: int


@dataclass(frozen=True)
class Plano:
    lotes: dict[str, int]  # na ordem dos produtos recebidos
    fator: Decimal | None  # só no proporcional


def _total(produtos: list[Produto], lotes: Mapping[str, int]) -> dict[str, Decimal]:
    total: dict[str, Decimal] = {}
    for p in produtos:
        for ing, q in p.consumo_por_lote.items():
            total[ing] = total.get(ing, Decimal(0)) + q * lotes[p.nome]
    return total


def _cabe(produtos: list[Produto], lotes: Mapping[str, int], disp: Quantidades) -> bool:
    return all(
        q <= disp.get(ing, Decimal(0)) for ing, q in _total(produtos, lotes).items()
    )


def _completar(
    produtos: list[Produto], lotes: dict[str, int], disp: Quantidades
) -> dict[str, int]:
    """Adiciona lotes, na ordem dos produtos, enquanto couber e sem passar do desejado."""
    for p in produtos:
        while lotes[p.nome] < p.lotes_desejados and _cabe(
            produtos, {**lotes, p.nome: lotes[p.nome] + 1}, disp
        ):
            lotes[p.nome] += 1
    return lotes


def plano_por_prioridade(produtos: list[Produto], disp: Quantidades) -> Plano:
    """Atende na ordem recebida (prioridade), lote a lote, até onde couber."""
    return Plano(_completar(produtos, {p.nome: 0 for p in produtos}, disp), None)


def plano_proporcional(
    produtos: list[Produto], disp: Quantidades, aproveitar_sobras: bool = False
) -> Plano:
    """fator = menor(1, menor(disponivel / necessario_total)); lotes = piso(desejado x fator).

    O cálculo usa Fraction para que o piso seja exato. Com `aproveitar_sobras`,
    completa lotes na ordem de prioridade (sem ultrapassar o desejado).
    """
    desejado = {p.nome: p.lotes_desejados for p in produtos}
    fator = Fraction(1)
    for ing, q in _total(produtos, desejado).items():
        if q > 0:
            fator = min(fator, Fraction(disp.get(ing, Decimal(0))) / Fraction(q))
    fator = max(fator, Fraction(0))
    lotes = {p.nome: int(p.lotes_desejados * fator) for p in produtos}  # piso (>=0)
    if aproveitar_sobras:
        lotes = _completar(produtos, lotes, disp)
    return Plano(lotes, Decimal(fator.numerator) / Decimal(fator.denominator))
