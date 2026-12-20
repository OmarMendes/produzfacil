from decimal import Decimal

from django import forms

from apps.ingredientes.models import Ingrediente
from apps.ingredientes.unidades import ESCOLHAS_UNIDADE, para_base


class _BaseQuantidade(forms.Form):
    ingrediente = forms.ModelChoiceField(queryset=Ingrediente.objects.none(), label="Ingrediente")
    quantidade = forms.DecimalField(min_value=Decimal("0"), decimal_places=3, max_digits=14, label="Quantidade")
    unidade = forms.ChoiceField(choices=ESCOLHAS_UNIDADE, label="Unidade")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Preparados não têm estoque (D8): só crus/comprados aparecem.
        self.fields["ingrediente"].queryset = Ingrediente.objects.filter(origem__isnull=True)

    def clean(self):
        dados = super().clean()
        ing, q, un = dados.get("ingrediente"), dados.get("quantidade"), dados.get("unidade")
        if ing is not None and q is not None and un:
            try:
                dados["quantidade_base"] = para_base(ing, q, un)
            except forms.ValidationError as e:
                self.add_error("unidade", e)
        return dados


class CompraForm(_BaseQuantidade):
    quantidade = forms.DecimalField(min_value=Decimal("0.001"), decimal_places=3, max_digits=14, label="Quantidade comprada")
    valor_total = forms.DecimalField(
        min_value=0, decimal_places=2, max_digits=12, required=False, label="Valor pago (R$)",
        help_text="O total da compra desta quantidade.",
    )
    observacao = forms.CharField(max_length=200, required=False, label="Observação (opcional)")

    def __init__(self, *args, mostrar_valor=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not mostrar_valor:  # funcionário não vê nem informa valores (D10)
            del self.fields["valor_total"]


class ContagemForm(_BaseQuantidade):
    quantidade = forms.DecimalField(min_value=Decimal("0"), decimal_places=3, max_digits=14, label="Quantidade que tem agora")
    observacao = forms.CharField(max_length=200, required=False, label="Observação (opcional)")


class CustoForm(forms.Form):
    valor_total = forms.DecimalField(min_value=0, decimal_places=2, max_digits=12, label="Valor pago (R$)")
