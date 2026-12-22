from decimal import Decimal

from django import forms

from apps.ingredientes.models import EmbalagemCompra, Ingrediente
from apps.ingredientes.unidades import ESCOLHAS_UNIDADE, arredondar, para_base


class _BaseQuantidade(forms.Form):
    ingrediente = forms.ModelChoiceField(queryset=Ingrediente.objects.none(), label="Ingrediente")
    quantidade = forms.DecimalField(min_value=Decimal("0"), decimal_places=3, max_digits=14, label="Quantidade")
    unidade = forms.ChoiceField(choices=ESCOLHAS_UNIDADE, label="Unidade ou embalagem")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Preparados não têm estoque (D8): só crus/comprados aparecem.
        self.fields["ingrediente"].queryset = Ingrediente.objects.filter(origem__isnull=True)
        # Embalagens cadastradas entram como unidades: "3 × Saco 5 kg" vira 15.000 g.
        self._embalagens = {f"emb_{e.pk}": e for e in EmbalagemCompra.objects.select_related("ingrediente")}
        opcoes = [("Unidades", ESCOLHAS_UNIDADE)]
        if self._embalagens:
            opcoes.append(("Embalagens", [(k, f"{e.nome} · {e.ingrediente.nome}") for k, e in self._embalagens.items()]))
        self.fields["unidade"].choices = opcoes

    def clean(self):
        dados = super().clean()
        ing, q, un = dados.get("ingrediente"), dados.get("quantidade"), dados.get("unidade")
        if ing is None or q is None or not un:
            return dados
        if un.startswith("emb_"):
            emb = self._embalagens[un]  # o ChoiceField já garantiu que existe e é desta empresa
            if emb.ingrediente_id != ing.pk:
                self.add_error("unidade", f"Esta embalagem é de {emb.ingrediente.nome}, não de {ing.nome}.")
            else:
                dados["quantidade_base"] = arredondar(q * emb.tamanho)
            return dados
        try:
            dados["quantidade_base"] = arredondar(para_base(ing, q, un))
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
