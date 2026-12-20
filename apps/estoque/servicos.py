"""Regras de estoque: saldo, compra, contagem e custo médio móvel (D3)."""
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Sum

from apps.ingredientes.models import Ingrediente

from .models import MovimentoEstoque

ZERO = Decimal(0)
QUATRO = Decimal("0.0001")


class ErroEstoque(Exception):
    """Operação de estoque inválida (mostrada ao usuário)."""


def saldo(ingrediente_id) -> Decimal:
    return MovimentoEstoque.objects.filter(ingrediente_id=ingrediente_id).aggregate(
        t=Sum("quantidade")
    )["t"] or ZERO


def saldos() -> dict:
    """{ingrediente_id: saldo} da empresa do contexto (uma consulta)."""
    linhas = MovimentoEstoque.objects.values("ingrediente_id").annotate(t=Sum("quantidade"))
    return {l["ingrediente_id"]: l["t"] for l in linhas}


def _travar(ingrediente) -> Ingrediente:
    """Bloqueia a linha do ingrediente: dois lançamentos simultâneos não corrompem o custo médio."""
    travado = Ingrediente.objects.select_for_update().get(pk=ingrediente.pk)
    if travado.eh_preparado:
        raise ErroEstoque("Item preparado não tem estoque próprio: lance o estoque do ingrediente cru.")
    return travado


def _novo_medio(saldo_antes, medio, quantidade, custo_unitario):
    if medio is None or saldo_antes <= 0:
        return custo_unitario.quantize(QUATRO, ROUND_HALF_UP)
    total = saldo_antes * medio + quantidade * custo_unitario
    return (total / (saldo_antes + quantidade)).quantize(QUATRO, ROUND_HALF_UP)


def registrar_compra(ingrediente, quantidade_base, usuario, custo_total=None, observacao="") -> MovimentoEstoque:
    """Entrada de estoque. Sem custo_total (funcionário) o custo fica pendente e o médio não muda."""
    if quantidade_base <= 0:
        raise ErroEstoque("A quantidade deve ser maior que zero.")
    ing = _travar(ingrediente)
    custo_unitario = None
    if custo_total is not None:
        if custo_total < 0:
            raise ErroEstoque("O valor não pode ser negativo.")
        custo_unitario = (custo_total / quantidade_base).quantize(QUATRO, ROUND_HALF_UP)
    antes = saldo(ing.pk)
    mov = MovimentoEstoque.objects.create(
        ingrediente=ing, tipo=MovimentoEstoque.Tipo.COMPRA, quantidade=quantidade_base,
        custo_unitario=custo_unitario, criado_por=usuario, observacao=observacao,
    )
    if custo_unitario is not None:
        ing.custo_medio = _novo_medio(antes, ing.custo_medio, quantidade_base, custo_unitario)
        ing.save(update_fields=["custo_medio"])
    return mov


def registrar_contagem(ingrediente, contado_base, usuario, observacao="") -> MovimentoEstoque | None:
    """Ajuste de inventário: grava a diferença entre o contado e o saldo. Sem diferença, nada."""
    if contado_base < 0:
        raise ErroEstoque("A quantidade contada não pode ser negativa.")
    ing = _travar(ingrediente)
    diferenca = contado_base - saldo(ing.pk)
    if diferenca == 0:
        return None
    return MovimentoEstoque.objects.create(
        ingrediente=ing, tipo=MovimentoEstoque.Tipo.AJUSTE, quantidade=diferenca,
        criado_por=usuario, observacao=observacao or "Contagem",
    )


def completar_custo(movimento, custo_total) -> MovimentoEstoque:
    """Dono informa o valor de uma compra lançada sem custo (D10).

    O custo médio é recalculado como se a compra tivesse entrado agora: aproximação
    documentada em DECISIONS D19.
    """
    if not movimento.custo_pendente:
        raise ErroEstoque("Esta compra já tem custo.")
    if custo_total < 0:
        raise ErroEstoque("O valor não pode ser negativo.")
    ing = _travar(movimento.ingrediente)
    unit = (custo_total / movimento.quantidade).quantize(QUATRO, ROUND_HALF_UP)
    movimento.custo_unitario = unit
    movimento.save(update_fields=["custo_unitario"])
    total_agora = saldo(ing.pk)
    antes = max(total_agora - movimento.quantidade, ZERO)
    ing.custo_medio = _novo_medio(antes, ing.custo_medio, movimento.quantidade, unit)
    ing.save(update_fields=["custo_medio"])
    return movimento
