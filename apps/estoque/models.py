from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.empresas.models import EmpresaModel
from apps.ingredientes.models import Ingrediente


class MovimentoEstoque(EmpresaModel):
    """Movimento imutável (trigger no banco): correção é um novo movimento (BUSINESS_RULES §7).

    Única alteração permitida: preencher custo_unitario de uma compra que estava sem custo (D10).
    """

    class Tipo(models.TextChoices):
        COMPRA = "compra", "Compra"
        AJUSTE = "ajuste_inventario", "Contagem/ajuste"

    ingrediente = models.ForeignKey(Ingrediente, on_delete=models.PROTECT, related_name="movimentos")
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    quantidade = models.DecimalField(max_digits=14, decimal_places=3)  # base, com sinal
    custo_unitario = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    observacao = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-criado_em", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo="compra", quantidade__gt=0) | Q(tipo="ajuste_inventario", quantidade__lt=0)
                | Q(tipo="ajuste_inventario", quantidade__gt=0),
                name="movimento_quantidade_coerente",
            )
        ]

    @property
    def custo_pendente(self):
        return self.tipo == self.Tipo.COMPRA and self.custo_unitario is None
