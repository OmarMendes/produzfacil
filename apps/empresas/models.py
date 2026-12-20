from django.conf import settings
from django.db import models

from .contexto import empresa_atual_id


class Empresa(models.Model):
    """O tenant. Só é criada pela função SQL criar_empresa() (ver servicos.py)."""

    nome = models.CharField(max_length=120)
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome


class UsuarioEmpresa(models.Model):
    class Perfil(models.TextChoices):
        DONO = "dono", "Dono"
        FUNCIONARIO = "funcionario", "Funcionário"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vinculos")
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name="vinculos")
    perfil = models.CharField(max_length=20, choices=Perfil.choices, default=Perfil.FUNCIONARIO)
    ativo = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["usuario", "empresa"], name="vinculo_unico")]

    @property
    def eh_dono(self):
        return self.perfil == self.Perfil.DONO


class EmpresaManager(models.Manager):
    """Filtro central por empresa: nunca repetido à mão nas telas.

    Sem empresa no contexto, devolve vazio. O RLS do banco é a segunda barreira.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        eid = empresa_atual_id()
        return qs.none() if eid is None else qs.filter(empresa_id=eid)


class EmpresaModel(models.Model):
    """Base de toda tabela de negócio. Toda subclasse precisa de política de RLS
    (ver rls.politica_empresa) — o teste de isolamento falha se faltar."""

    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, editable=False)

    objects = EmpresaManager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.empresa_id is None:
            eid = empresa_atual_id()
            if eid is None:
                raise RuntimeError("Sem empresa no contexto: não é possível gravar.")
            self.empresa_id = eid
        super().save(*args, **kwargs)
