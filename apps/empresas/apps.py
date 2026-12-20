from django.apps import AppConfig
from django.db.models.signals import post_migrate


class EmpresasConfig(AppConfig):
    name = "apps.empresas"

    def ready(self):
        post_migrate.connect(_conceder_privilegios, sender=self)


def _conceder_privilegios(sender, using, **kwargs):
    """Depois de migrar (como dono), dá ao usuário da aplicação só o necessário.

    O RLS é que limita as linhas; aqui só se limitam as operações.
    """
    from django.conf import settings
    from django.db import connections

    conexao = connections[using]
    app_user = settings.DATABASES["default"]["USER"]
    if conexao.settings_dict["USER"] == app_user:
        return  # migrar com o próprio usuário da aplicação não concede nada
    u = conexao.ops.quote_name(app_user)
    with conexao.cursor() as c:
        c.execute(f"GRANT USAGE ON SCHEMA public TO {u}")
        c.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {u}")
        c.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {u}")
