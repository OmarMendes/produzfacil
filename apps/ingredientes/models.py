from django.db import models

from apps.empresas.models import EmpresaModel


class Ingrediente(EmpresaModel):
    class Unidade(models.TextChoices):
        GRAMA = "g", "Gramas (g)"
        MILILITRO = "ml", "Mililitros (ml)"
        UNIDADE = "un", "Unidades (un)"

    nome = models.CharField(max_length=120)
    unidade_base = models.CharField(max_length=2, choices=Unidade.choices)
    estoque_minimo = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    # Custo médio móvel por unidade base. Nulo = ainda sem custo informado (D3, D10).
    custo_medio = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, editable=False)
    # g por ml: permite converter peso <-> volume (BUSINESS_RULES §6).
    densidade = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    # Preparado (D8): aponta para o ingrediente cru e guarda o rendimento (0,6 = 60%). Sem estoque próprio.
    origem = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="preparados"
    )
    rendimento_preparo = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)

    class Meta:
        ordering = ["nome"]
        constraints = [
            models.UniqueConstraint(fields=["empresa", "nome"], name="ingrediente_nome_unico"),
            models.CheckConstraint(
                condition=models.Q(origem__isnull=True, rendimento_preparo__isnull=True)
                | models.Q(origem__isnull=False, rendimento_preparo__gt=0, rendimento_preparo__lte=1),
                name="ingrediente_preparado_coerente",
            ),
        ]

    @property
    def minimo_texto(self):
        from .unidades import exibir

        return exibir(self.estoque_minimo, self.unidade_base)

    @property
    def eh_preparado(self):
        return self.origem_id is not None

    def __str__(self):
        return self.nome


class EmbalagemCompra(EmpresaModel):
    """Como o ingrediente é vendido (ex.: saco de 5 kg). A primeira cadastrada é a usada na lista de compras (D20)."""

    ingrediente = models.ForeignKey(Ingrediente, on_delete=models.CASCADE, related_name="embalagens")
    nome = models.CharField(max_length=80)
    tamanho = models.DecimalField(max_digits=14, decimal_places=3)  # na unidade base do ingrediente
    preco = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [models.CheckConstraint(condition=models.Q(tamanho__gt=0), name="embalagem_tamanho_positivo")]
