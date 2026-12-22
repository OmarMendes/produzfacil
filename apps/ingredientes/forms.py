from decimal import ROUND_HALF_UP, Decimal

from django import forms

from .models import Ingrediente
from .unidades import ESCOLHAS_UNIDADE, arredondar, para_base, para_unidade


class IngredienteForm(forms.ModelForm):
    unidade_minimo = forms.ChoiceField(
        choices=[("", "Mesma unidade base")] + ESCOLHAS_UNIDADE, required=False, label="Unidade do mínimo",
    )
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
            "estoque_minimo": "Estoque mínimo",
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
        # A unidade base é a língua em que estoque, receitas e embalagens foram gravados:
        # depois que existe qualquer um deles, ela não pode mais mudar.
        self.unidade_travada = bool(self.instance.pk) and self._em_uso()
        if self.unidade_travada:
            self.fields["unidade_base"].disabled = True
            self.fields["unidade_base"].help_text = (
                "Travada: este ingrediente já tem estoque, receita, embalagem ou preparado ligado a ele."
            )
        if self.instance.pk:
            q, un = _mostrar_minimo(self.instance.estoque_minimo, self.instance.unidade_base)
            self.initial["estoque_minimo"], self.initial["unidade_minimo"] = q, un
        else:
            self.initial.setdefault("unidade_minimo", "")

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
        self._converter_minimo(dados)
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

    def _converter_minimo(self, dados):
        """O mínimo é digitado numa unidade qualquer e gravado na unidade base."""
        valor, sigla, base = dados.get("estoque_minimo"), dados.get("unidade_minimo"), dados.get("unidade_base")
        if valor is None or not base or not sigla or sigla == base:
            return
        try:
            convertido = para_unidade(valor, sigla, base, dados.get("densidade"))
            dados["estoque_minimo"] = convertido.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        except forms.ValidationError as e:
            self.add_error("unidade_minimo", e)

    def _em_uso(self):
        from apps.estoque.models import MovimentoEstoque
        from apps.receitas.models import ItemReceita

        i = self.instance
        return (
            MovimentoEstoque.objects.filter(ingrediente=i).exists()
            or ItemReceita.objects.filter(ingrediente=i).exists()
            or i.embalagens.exists()
            or Ingrediente.objects.filter(origem=i).exists()
        )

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
                d["tamanho_base"] = arredondar(para_base(self.ingrediente, d["tamanho"], d["unidade"]))
            except forms.ValidationError as e:
                self.add_error("unidade", e)
        return d


def _mostrar_minimo(valor, base):
    """Mínimo gravado na base -> (número, unidade) mais legível para editar: 2000 g vira 2 kg."""
    if base == "g" and valor >= 1000:
        return (valor / 1000).normalize(), "kg"
    if base == "ml" and valor >= 1000:
        return (valor / 1000).normalize(), "l"
    return valor.normalize(), base
