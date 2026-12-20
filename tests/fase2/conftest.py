from decimal import Decimal as D

import pytest

from apps.contas.models import Usuario
from apps.empresas.contexto import contexto
from apps.empresas.servicos import criar_empresa, vincular_usuario
from apps.ingredientes.models import Ingrediente

SENHA = "senha-forte-123"


def novo_usuario(email):
    return Usuario.objects.create_user(email, SENHA, nome=email.split("@")[0])


def nova_empresa(usuario, nome):
    with contexto(usuario.pk, None):
        return criar_empresa(usuario.pk, nome)


class Fabrica:
    """Uma empresa com dono e funcionário, e atalho para rodar código no contexto dela."""

    def __init__(self, sufixo):
        self.dono = novo_usuario(f"dono{sufixo}@ex.com")
        self.func = novo_usuario(f"func{sufixo}@ex.com")
        self.id = nova_empresa(self.dono, f"Fábrica {sufixo}")
        with contexto(self.dono.pk, self.id):
            vincular_usuario(self.id, self.func.pk, "funcionario")

    def ctx(self, usuario=None):
        return contexto((usuario or self.dono).pk, self.id)

    def ingrediente(self, nome, unidade="g", **extra):
        with self.ctx():
            return Ingrediente.objects.create(nome=nome, unidade_base=unidade, **extra)


@pytest.fixture
def fa(db):
    return Fabrica("a")


@pytest.fixture
def fb(db):
    return Fabrica("b")


def d(x):
    return D(str(x))
