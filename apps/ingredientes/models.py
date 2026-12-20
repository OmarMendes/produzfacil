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

    class Meta:
        ordering = ["nome"]
        constraints = [models.UniqueConstraint(fields=["empresa", "nome"], name="ingrediente_nome_unico")]

    def __str__(self):
        return self.nome
