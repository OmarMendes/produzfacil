import pytest
from django.db import connection

from apps.contas.models import Usuario
from apps.empresas.contexto import contexto
from apps.empresas.servicos import criar_empresa
from apps.ingredientes.models import Ingrediente

SENHA = "senha-forte-123"


def _usuario(email):
    return Usuario.objects.create_user(email, SENHA, nome=email.split("@")[0])


def _empresa(usuario, nome):
    with contexto(usuario.pk, None):
        return criar_empresa(usuario.pk, nome)


def _ingrediente(usuario, empresa_id, nome):
    with contexto(usuario.pk, empresa_id):
        return Ingrediente.objects.create(nome=nome, unidade_base="g").pk


@pytest.fixture
def cenario(db):
    """Duas fábricas independentes, cada uma com um dono e um ingrediente."""
    a, b = _usuario("a@exemplo.com"), _usuario("b@exemplo.com")
    ea, eb = _empresa(a, "Salgados A"), _empresa(b, "Salgados B")
    return type(
        "Cenario",
        (),
        dict(
            ua=a, ub=b, ea=ea, eb=eb,
            ia=_ingrediente(a, ea, "Farinha A"),
            ib=_ingrediente(b, eb, "Farinha B"),
        ),
    )


def consulta(sql, params=None):
    with connection.cursor() as c:
        c.execute(sql, params or [])
        return c.fetchall()
