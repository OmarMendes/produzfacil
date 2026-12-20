"""Fórmulas centrais (BUSINESS_RULES §2, §3, §4, §9, §10). Python puro, Decimal."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from typing import Mapping

Quantidades = Mapping[str, Decimal]
ZERO = Decimal(0)


def _piso(x: Decimal) -> int:
    return int(x.to_integral_value(rounding=ROUND_FLOOR))


def _teto(x: Decimal) -> int:
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def disponivel(fisico: Decimal, reservado: Decimal = ZERO) -> Decimal:
    """disponivel = estoque_fisico - reservado."""
    return fisico - reservado


@dataclass(frozen=True)
class Capacidade:
    lotes: int
    limitante: str | None
    razoes: dict[str, Decimal]  # disponivel / consumo_por_lote, sem arredondar


def lotes_possiveis(consumo: Quantidades, disp: Quantidades) -> Capacidade:
    """lotes = piso(menor(disponivel / consumo_por_lote)).

    Ingrediente ausente de `disp` conta como zero. O mínimo de estoque não
    entra aqui (D5).
    """
    razoes = {
        ing: disp.get(ing, ZERO) / q for ing, q in consumo.items() if q > 0
    }
    if not razoes:
        raise ValueError("receita sem consumo de ingredientes")
    limitante = min(razoes, key=lambda i: razoes[i])
    return Capacidade(_piso(max(razoes[limitante], ZERO)), limitante, razoes)


def unidades_boas(lotes: int, rendimento: Decimal, perda: Decimal) -> int:
    """piso(lotes x rendimento x (1 - perda))."""
    _validar_perda(perda)
    return _piso(Decimal(lotes) * rendimento * (1 - perda))


def lotes_da_meta(meta: Decimal | int, rendimento: Decimal, perda: Decimal) -> int:
    """teto(meta / (rendimento x (1 - perda)))."""
    _validar_perda(perda)
    if rendimento <= 0:
        raise ValueError("rendimento deve ser positivo")
    return _teto(Decimal(meta) / (rendimento * (1 - perda)))


def necessario(consumo: Quantidades, lotes: int) -> dict[str, Decimal]:
    return {ing: q * lotes for ing, q in consumo.items()}


def falta(consumo: Quantidades, lotes: int, disp: Quantidades) -> dict[str, Decimal]:
    """falta = maior(0, necessario - disponivel). Ignora estoque mínimo (D5)."""
    return {
        ing: max(ZERO, q - disp.get(ing, ZERO))
        for ing, q in necessario(consumo, lotes).items()
    }


def compra(
    consumo: Quantidades,
    lotes: int,
    disp: Quantidades,
    minimo: Quantidades | None = None,
    repor_minimo: bool = True,
) -> dict[str, Decimal]:
    """compra = maior(0, necessario + estoque_minimo - disponivel).

    Com `repor_minimo=False` equivale a `falta`.
    """
    minimo = minimo or {}
    return {
        ing: max(
            ZERO,
            q + (minimo.get(ing, ZERO) if repor_minimo else ZERO)
            - disp.get(ing, ZERO),
        )
        for ing, q in necessario(consumo, lotes).items()
    }


def embalagens(quantidade: Decimal, tamanho: Decimal) -> int:
    """teto(quantidade / tamanho_da_embalagem)."""
    if tamanho <= 0:
        raise ValueError("tamanho da embalagem deve ser positivo")
    return _teto(quantidade / tamanho)


def cru_necessario(preparado: Decimal, rendimento_do_preparo: Decimal) -> Decimal:
    """cru = preparado / rendimento do preparo (ex.: 6 kg desfiado, 0,6 -> 10 kg)."""
    if not 0 < rendimento_do_preparo <= 1:
        raise ValueError("rendimento do preparo deve estar em (0, 1]")
    return preparado / rendimento_do_preparo


def custo_unitario(
    consumo: Quantidades, custo_medio: Quantidades, unidades: int
) -> Decimal:
    """soma(quantidade x custo_medio) / unidades_boas, por lote."""
    if unidades <= 0:
        raise ValueError("unidades deve ser positivo")
    total = sum((q * custo_medio[ing] for ing, q in consumo.items()), ZERO)
    return total / unidades


def preco_sugerido(custo: Decimal, margem: Decimal) -> Decimal:
    """Margem sobre o preço de venda: preco = custo / (1 - margem) (D12)."""
    if not 0 <= margem < 1:
        raise ValueError("margem deve estar em [0, 1)")
    return custo / (1 - margem)


def _validar_perda(perda: Decimal) -> None:
    if not 0 <= perda < 1:
        raise ValueError("perda deve estar em [0, 1)")
