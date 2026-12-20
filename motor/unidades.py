"""Conversão de unidades (BUSINESS_RULES §6)."""
from __future__ import annotations

from decimal import Decimal

from .erros import ConversaoAusente

# sigla -> (grandeza, fator para a unidade base: g, ml ou un)
UNIDADES: dict[str, tuple[str, Decimal]] = {
    "g": ("massa", Decimal(1)),
    "kg": ("massa", Decimal(1000)),
    "mg": ("massa", Decimal("0.001")),
    "ml": ("volume", Decimal(1)),
    "l": ("volume", Decimal(1000)),
    "un": ("unidade", Decimal(1)),
    "dz": ("unidade", Decimal(12)),
}


def converter(
    quantidade: Decimal, de: str, para: str, densidade: Decimal | None = None
) -> Decimal:
    """Converte entre unidades. `densidade` = g por ml, só para massa<->volume."""
    if de not in UNIDADES or para not in UNIDADES:
        raise ConversaoAusente(f"unidade desconhecida: {de!r} ou {para!r}")
    g_de, f_de = UNIDADES[de]
    g_para, f_para = UNIDADES[para]
    base = quantidade * f_de
    if g_de != g_para:
        pares = {("massa", "volume"), ("volume", "massa")}
        if (g_de, g_para) not in pares or not densidade or densidade <= 0:
            raise ConversaoAusente(f"sem fator para converter {de} em {para}")
        base = base / densidade if g_de == "massa" else base * densidade
    return base / f_para
