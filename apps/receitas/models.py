from django.db import models
from django.db.models import Q

from apps.empresas.models import EmpresaModel
from apps.ingredientes.models import Ingrediente


class Receita(EmpresaModel):
    class Tipo(models.TextChoices):
        PRODUTO = "produto", "Produto (ex.: coxinha)"
        SUB = "sub", "Sub-receita (ex.: massa, recheio)"

    class Unidade(models.TextChoices):
        UNIDADE = "un", "unidades"
        GRAMA = "g", "gramas"
        MILILITRO = "ml", "mililitros"

    nome = models.CharField(max_length=120)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.PRODUTO)
    unidade = models.CharField(max_length=2, choices=Unidade.choices, default=Unidade.UNIDADE)
    peso_unitario = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # g, produto
    margem_desejada = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)  # fração, sobre o preço (D12)
    preco_venda = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    versao_atual = models.ForeignKey(
        "VersaoReceita", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )

    class Meta:
        ordering = ["nome"]
        constraints = [models.UniqueConstraint(fields=["empresa", "nome"], name="receita_nome_unico")]

    def __str__(self):
        return self.nome


class VersaoReceita(EmpresaModel):
    """Cada 'nova versão' copia a anterior; as antigas ficam só para consulta (BUSINESS_RULES §7)."""

    receita = models.ForeignKey(Receita, on_delete=models.CASCADE, related_name="versoes")
    numero = models.PositiveIntegerField()
    rendimento = models.DecimalField(max_digits=14, decimal_places=3)  # saída por lote, na unidade da receita
    perda = models.DecimalField(max_digits=5, decimal_places=4, default=0)  # fração (0,05 = 5%)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-numero"]
        constraints = [
            models.UniqueConstraint(fields=["receita", "numero"], name="versao_numero_unico"),
            models.CheckConstraint(condition=Q(rendimento__gt=0), name="versao_rendimento_positivo"),
            models.CheckConstraint(condition=Q(perda__gte=0, perda__lt=1), name="versao_perda_valida"),
        ]


class ItemReceita(EmpresaModel):
    versao = models.ForeignKey(VersaoReceita, on_delete=models.CASCADE, related_name="itens")
    ingrediente = models.ForeignKey(Ingrediente, null=True, blank=True, on_delete=models.PROTECT)
    sub_receita = models.ForeignKey(Receita, null=True, blank=True, on_delete=models.PROTECT, related_name="usada_em")
    quantidade = models.DecimalField(max_digits=14, decimal_places=3)  # ingrediente: unidade base; sub: unidade da sub

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(ingrediente__isnull=False, sub_receita__isnull=True)
                           | Q(ingrediente__isnull=True, sub_receita__isnull=False)),
                name="item_um_dos_dois",
            ),
            models.CheckConstraint(condition=Q(quantidade__gt=0), name="item_quantidade_positiva"),
            models.UniqueConstraint(fields=["versao", "ingrediente"], name="item_ingrediente_unico",
                                    condition=Q(ingrediente__isnull=False)),
            models.UniqueConstraint(fields=["versao", "sub_receita"], name="item_sub_unica",
                                    condition=Q(sub_receita__isnull=False)),
        ]

    @property
    def nome(self):
        return self.ingrediente.nome if self.ingrediente_id else self.sub_receita.nome
