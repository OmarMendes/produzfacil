"""Expansão de sub-receitas (BUSINESS_RULES §5)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .erros import CicloDeReceita, ErroMotor


@dataclass(frozen=True)
class Item:
    nome: str  # ingrediente ou sub-receita
    quantidade: Decimal  # na unidade base; de sub-receita = quantidade da saída
    sub: bool = False


@dataclass(frozen=True)
class Receita:
    rendimento: Decimal  # saída por lote (unidades, ou g/ml se sub-receita)
    itens: list[Item] = field(default_factory=list)


def expandir(
    nome: str, receitas: dict[str, Receita], _pilha: tuple[str, ...] = ()
) -> dict[str, Decimal]:
    """Consumo de ingredientes básicos de UM lote da receita `nome`.

    Recusa ciclos (direto ou indireto) com CicloDeReceita.
    """
    if nome in _pilha:
        raise CicloDeReceita(" -> ".join((*_pilha, nome)))
    if nome not in receitas:
        raise ErroMotor(f"receita desconhecida: {nome}")
    total: dict[str, Decimal] = {}
    for item in receitas[nome].itens:
        if item.sub:
            sub = receitas.get(item.nome)
            if sub is None:
                raise ErroMotor(f"sub-receita desconhecida: {item.nome}")
            if sub.rendimento <= 0:
                raise ValueError("rendimento da sub-receita deve ser positivo")
            fator = item.quantidade / sub.rendimento
            filho = expandir(item.nome, receitas, (*_pilha, nome))
            for ing, q in filho.items():
                total[ing] = total.get(ing, Decimal(0)) + q * fator
        else:
            total[item.nome] = total.get(item.nome, Decimal(0)) + item.quantidade
    return total
