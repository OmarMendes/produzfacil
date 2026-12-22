from decimal import Decimal

from django import forms

from apps.ingredientes.models import Ingrediente
from apps.ingredientes.unidades import ESCOLHAS_UNIDADE, arredondar, para_base, para_unidade

from . import servicos
from .models import Receita


class ReceitaForm(forms.Form):
    nome = forms.CharField(max_length=120, label="Nome")
    tipo = forms.ChoiceField(choices=Receita.Tipo.choices, label="Tipo")
    unidade = forms.ChoiceField(choices=Receita.Unidade.choices, label="Rende em", initial="un")
    rendimento = forms.DecimalField(min_value=Decimal("0.001"), decimal_places=3, max_digits=14, label="Rendimento de um lote")
    perda_percentual = forms.DecimalField(
        min_value=0, max_value=Decimal("99.99"), decimal_places=2, initial=0, label="Perda na produção (%)",
        help_text="Ex.: de 100 salgados, 5 não saem bons → 5.",
    )
    peso_unitario = forms.DecimalField(min_value=0, decimal_places=2, required=False, label="Peso de cada unidade (g)")
    margem_percentual = forms.DecimalField(
        min_value=0, max_value=Decimal("99.99"), decimal_places=2, required=False, label="Margem desejada (%)",
        help_text="Sobre o preço de venda: custo R$ 3 e margem 40% → preço R$ 5.",
    )
    preco_venda = forms.DecimalField(min_value=0, decimal_places=2, required=False, label="Preço de venda atual (R$, opcional)")

    def __init__(self, *args, receita=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.receita = receita
        if receita is not None:  # o tipo e a unidade não mudam depois de criada (itens dependem deles)
            del self.fields["tipo"]
            del self.fields["unidade"]

    def clean_nome(self):
        nome = self.cleaned_data["nome"].strip()
        repetidas = Receita.objects.filter(nome__iexact=nome)
        if self.receita:
            repetidas = repetidas.exclude(pk=self.receita.pk)
        if repetidas.exists():
            raise forms.ValidationError("Você já tem uma receita com este nome.")
        return nome

    def clean(self):
        d = super().clean()
        tipo = d.get("tipo") or (self.receita.tipo if self.receita else None)
        unidade = d.get("unidade") or (self.receita.unidade if self.receita else None)
        if tipo == Receita.Tipo.PRODUTO and unidade and unidade != "un":
            self.add_error("unidade", "Produto final rende em unidades.")
        return d


class ItemForm(forms.Form):
    item = forms.ChoiceField(label="Ingrediente ou sub-receita")
    quantidade = forms.DecimalField(min_value=Decimal("0.001"), decimal_places=3, max_digits=14, label="Quantidade")
    unidade = forms.ChoiceField(choices=ESCOLHAS_UNIDADE, label="Unidade")

    def __init__(self, *args, receita, **kwargs):
        super().__init__(*args, **kwargs)
        self.receita = receita
        self._ingredientes = {f"i{i.pk}": i for i in Ingrediente.objects.all()}
        self._subs = {
            f"r{r.pk}": r for r in Receita.objects.filter(tipo=Receita.Tipo.SUB).exclude(pk=receita.pk)
        }
        self.fields["item"].choices = [("", "Escolha...")] + [
            ("Ingredientes", [(k, i.nome) for k, i in self._ingredientes.items()]),
            ("Sub-receitas", [(k, r.nome) for k, r in self._subs.items()]),
        ]

    def clean(self):
        d = super().clean()
        chave, q, un = d.get("item"), d.get("quantidade"), d.get("unidade")
        if not (chave and q and un):
            return d
        if chave in self._ingredientes:
            ing = self._ingredientes[chave]
            try:
                d["ingrediente"], d["quantidade_final"] = ing, arredondar(para_base(ing, q, un))
            except forms.ValidationError as e:
                self.add_error("unidade", e)
        elif chave in self._subs:
            sub = self._subs[chave]
            try:
                d["sub"], d["quantidade_final"] = sub, arredondar(para_unidade(q, un, sub.unidade))
            except forms.ValidationError:
                self.add_error("unidade", f"Use uma unidade compatível com {sub.get_unidade_display()}.")
                return d
            if servicos.existe_ciclo(self.receita, sub):
                self.add_error("item", "Isso criaria um ciclo: a sub-receita já usa esta receita.")
        else:
            self.add_error("item", "Escolha um item da lista.")
        return d
