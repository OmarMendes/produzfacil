from decimal import Decimal

from django import forms

from .models import Ingrediente
from .unidades import ESCOLHAS_UNIDADE, para_base


class IngredienteForm(forms.ModelForm):
    rendimento_percentual = forms.DecimalField(
        label="Rendimento do preparo (%)", required=False, min_value=Decimal("0.01"), max_value=100,
        decimal_places=2, help_text="Ex.: 1 kg de frango cru rende 600 g desfiado → 60.",
    )

    class Meta:
        model = Ingrediente
        fields = ["nome", "unidade_base", "estoque_minimo", "densidade", "origem"]
        labels = {
            "origem": "É preparado a partir de (ingrediente cru)",
            "densidade": "Densidade (g por ml)",
            "estoque_minimo": "Estoque mínimo (na unidade base)",
        }
        help_texts = {
            "densidade": "Opcional. Só preencha se for usar peso e volume juntos (ex.: leite ≈ 1,03).",
            "origem": "Deixe em branco se você compra este item como está.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cru = Ingrediente.objects.filter(origem__isnull=True)  # já filtrado pela empresa
        if self.instance.pk:
            cru = cru.exclude(pk=self.instance.pk)
        self.fields["origem"].queryset = cru
        self.fields["origem"].required = False
        if self.instance.pk and self.instance.rendimento_preparo:
            self.initial["rendimento_percentual"] = (self.instance.rendimento_preparo * 100).normalize()

    def clean_nome(self):
        nome = self.cleaned_data["nome"].strip()
        repetidos = Ingrediente.objects.filter(nome__iexact=nome)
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

    def clean_densidade(self):
        d = self.cleaned_data.get("densidade")
        if d is not None and d <= 0:
            raise forms.ValidationError("Deve ser maior que zero.")
        return d

    def clean(self):
        dados = super().clean()
        origem, pct = dados.get("origem"), dados.get("rendimento_percentual")
        if origem and not pct:
            self.add_error("rendimento_percentual", "Informe quanto o preparo rende.")
        if pct and not origem:
            self.add_error("origem", "Escolha o ingrediente cru.")
        if origem:
            if dados.get("unidade_base") and dados["unidade_base"] != origem.unidade_base:
                self.add_error("unidade_base", "Use a mesma unidade do ingrediente cru.")
            if self.instance.pk and self._tem_estoque():
                raise forms.ValidationError(
                    "Este ingrediente já tem movimentos de estoque; não pode virar preparado (D8)."
                )
        return dados

    def _tem_estoque(self):
        from apps.estoque.models import MovimentoEstoque

        return MovimentoEstoque.objects.filter(ingrediente=self.instance).exists()

    def save(self, commit=True):
        obj = super().save(commit=False)
        pct = self.cleaned_data.get("rendimento_percentual")
        obj.rendimento_preparo = (pct / 100) if (obj.origem_id and pct) else None
        if commit:
            obj.save()
        return obj


class EmbalagemForm(forms.Form):
    nome = forms.CharField(max_length=80, label="Nome da embalagem", help_text="Ex.: Saco 5 kg")
    tamanho = forms.DecimalField(min_value=Decimal("0.001"), decimal_places=3, max_digits=14, label="Quanto vem nela")
    unidade = forms.ChoiceField(choices=ESCOLHAS_UNIDADE, label="Unidade")
    preco = forms.DecimalField(min_value=0, decimal_places=2, max_digits=10, required=False, label="Preço (R$, opcional)")

    def __init__(self, *args, ingrediente, **kwargs):
        super().__init__(*args, **kwargs)
        self.ingrediente = ingrediente

    def clean(self):
        d = super().clean()
        if d.get("tamanho") and d.get("unidade"):
            try:
                d["tamanho_base"] = para_base(self.ingrediente, d["tamanho"], d["unidade"])
            except forms.ValidationError as e:
                self.add_error("unidade", e)
        return d
