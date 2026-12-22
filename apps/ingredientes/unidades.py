"""Unidades e conversões no Django: usa o motor (Python puro) e a densidade do ingrediente."""
from decimal import ROUND_HALF_UP, Decimal

from django import forms

from motor import ConversaoAusente, converter

ROTULOS = {
    "g": "g (grama)", "kg": "kg (quilo)", "ml": "ml (mililitro)",
    "l": "L (litro)", "un": "un (unidade)", "dz": "dz (dúzia)",
}
ESCOLHAS_UNIDADE = list(ROTULOS.items())


def arredondar(q: Decimal) -> Decimal:
    """3 casas, como as colunas do banco: o que se calcula é o que fica gravado."""
    return q.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def para_unidade(quantidade: Decimal, sigla: str, unidade_destino: str, densidade=None) -> Decimal:
    """Converte para a unidade destino ou levanta ValidationError em palavras da cozinha."""
    try:
        return converter(quantidade, sigla, unidade_destino, densidade=densidade)
    except ConversaoAusente:
        raise forms.ValidationError(
            "Não dá para converter essa unidade. Para usar peso e volume juntos, "
            "informe a densidade do ingrediente (g por ml)."
        )


def para_base(ingrediente, quantidade: Decimal, sigla: str) -> Decimal:
    return para_unidade(quantidade, sigla, ingrediente.unidade_base, ingrediente.densidade)


def exibir(quantidade: Decimal, unidade_base: str) -> str:
    """12500 g -> '12,5 kg'; 1500 ml -> '1,5 L'. Só para mostrar na tela."""
    q = Decimal(quantidade)
    if unidade_base == "g" and abs(q) >= 1000:
        q, u = q / 1000, "kg"
    elif unidade_base == "ml" and abs(q) >= 1000:
        q, u = q / 1000, "L"
    else:
        u = unidade_base
    texto = f"{q.quantize(Decimal('0.001')).normalize():f}".replace(".", ",")
    return f"{texto} {u}"
