from django import forms

from .models import Ingrediente


class IngredienteForm(forms.ModelForm):
    class Meta:
        model = Ingrediente
        fields = ["nome", "unidade_base", "estoque_minimo"]

    def clean_nome(self):
        nome = self.cleaned_data["nome"].strip()
        repetidos = Ingrediente.objects.filter(nome__iexact=nome)  # já filtrado pela empresa
        if self.instance.pk:
            repetidos = repetidos.exclude(pk=self.instance.pk)
        if repetidos.exists():
            raise forms.ValidationError("Você já cadastrou este ingrediente.")
        return nome

    def clean_estoque_minimo(self):
        valor = self.cleaned_data["estoque_minimo"]
        if valor < 0:
            raise forms.ValidationError("Não pode ser negativo.")
        return valor
