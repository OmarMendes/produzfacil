from django.db import connection


def criar_empresa(usuario_id, nome):
    """Cria a empresa e o vínculo de dono, atomicamente, via função SQL.

    A aplicação não tem permissão de INSERT direto em Empresa (RLS); a função
    confere que o usuário é o do contexto da transação.
    """
    with connection.cursor() as c:
        c.execute("SELECT criar_empresa(%s, %s)", [usuario_id, nome])
        return c.fetchone()[0]


def vincular_usuario(empresa_id, usuario_id, perfil):
    """Vincula um usuário à empresa. Só o dono da empresa (usuário do contexto) pode."""
    with connection.cursor() as c:
        c.execute("SELECT adicionar_vinculo(%s, %s, %s)", [empresa_id, usuario_id, perfil])
