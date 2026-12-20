"""Empresa/usuário correntes: variáveis de transação lidas pelas políticas de RLS.

`set_config(..., true)` vale só até o fim da transação atual; por isso o
middleware abre uma transação por requisição e este módulo exige uma aberta.
"""
from contextlib import contextmanager
from contextvars import ContextVar

from django.db import connection

SESSAO_EMPRESA = "empresa_ativa_id"

_empresa_id: ContextVar[int | None] = ContextVar("empresa_id", default=None)
_usuario_id: ContextVar[int | None] = ContextVar("usuario_id", default=None)


def empresa_atual_id():
    return _empresa_id.get()


def usuario_atual_id():
    return _usuario_id.get()


def definir_contexto(usuario_id=None, empresa_id=None):
    if not connection.in_atomic_block:
        raise RuntimeError("definir_contexto exige uma transação aberta (transaction.atomic).")
    with connection.cursor() as c:
        c.execute(
            "SELECT set_config('app.usuario_id', %s, true), set_config('app.empresa_id', %s, true)",
            ["" if usuario_id is None else str(usuario_id), "" if empresa_id is None else str(empresa_id)],
        )
    _usuario_id.set(usuario_id)
    _empresa_id.set(empresa_id)


def limpar_contexto():
    definir_contexto(None, None)


@contextmanager
def contexto(usuario_id=None, empresa_id=None):
    """Define o contexto dentro do bloco e restaura o anterior ao sair."""
    antes = (usuario_atual_id(), empresa_atual_id())
    definir_contexto(usuario_id, empresa_id)
    try:
        yield
    finally:
        definir_contexto(*antes)
