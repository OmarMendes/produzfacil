"""Dados de exemplo: a coxinha e o risole do documento do projeto (receita ilustrativa).

Os preços são inventados só para dar custo aos exemplos; troque pelos seus.
"""
from decimal import Decimal as D

from django.db import transaction

from apps.estoque.servicos import registrar_compra
from apps.ingredientes.models import EmbalagemCompra, Ingrediente
from apps.receitas.models import ItemReceita, Receita
from apps.receitas.servicos import criar_receita

# nome: (unidade, estoque na base, valor pago pelo estoque, (nome da embalagem, tamanho, preço), mínimo)
INGREDIENTES = {
    "Farinha de trigo": ("g", 8000, D("35.20"), ("Saco 5 kg", 5000, D("22.00")), 0),
    "Frango desfiado": ("g", 9000, D("288.00"), ("Pacote 1 kg", 1000, D("32.00")), 0),
    "Leite": ("ml", 5000, D("27.50"), ("Caixa 1 L", 1000, D("5.50")), 0),
    "Margarina": ("g", 2000, D("30.00"), ("Pote 500 g", 500, D("7.50")), 0),
    "Farinha de rosca": ("g", 4000, D("32.00"), ("Pacote 1 kg", 1000, D("8.00")), 0),
    "Presunto": ("g", 20000, D("800.00"), None, 0),
    "Queijo": ("g", 20000, D("900.00"), None, 0),
}
# receita: (lote, perda, margem, {ingrediente: quantidade por lote na base})
RECEITAS = {
    "Coxinha de frango": (100, D("0.05"), D("0.40"), {
        "Farinha de trigo": 2000, "Frango desfiado": 3000, "Leite": 1000, "Margarina": 300, "Farinha de rosca": 1000}),
    "Risole": (100, D("0.05"), D("0.40"), {
        "Farinha de trigo": 2000, "Leite": 1500, "Margarina": 200, "Farinha de rosca": 1000,
        "Presunto": 1000, "Queijo": 1000}),
}


class ExemploJaCarregado(Exception):
    pass


@transaction.atomic
def carregar(usuario):
    """Cria ingredientes, estoque (com custo), embalagens e receitas. Rodar dentro do contexto da empresa."""
    if Ingrediente.objects.filter(nome__in=list(INGREDIENTES)).exists():
        raise ExemploJaCarregado("Esta fábrica já tem ingredientes do exemplo.")
    por_nome = {}
    for nome, (un, estoque, valor, emb, minimo) in INGREDIENTES.items():
        ing = Ingrediente.objects.create(nome=nome, unidade_base=un, estoque_minimo=minimo)
        registrar_compra(ing, D(estoque), usuario, custo_total=valor, observacao="Estoque do exemplo")
        if emb:
            EmbalagemCompra.objects.create(ingrediente=ing, nome=emb[0], tamanho=D(emb[1]), preco=emb[2])
        por_nome[nome] = ing
    for nome, (lote, perda, margem, itens) in RECEITAS.items():
        r = criar_receita(nome, "produto", "un", D(lote), perda, margem=margem)
        for ing_nome, qtd in itens.items():
            ItemReceita.objects.create(versao=r.versao_atual, ingrediente=por_nome[ing_nome], quantidade=D(qtd))
