"""Fixtures de banco para os testes Django.

Os testes rodam no banco `<DB_NAME>_test` (criado pelo Docker) com o mesmo desenho
de produção: migrações pelo dono, consultas pelo usuário da aplicação (sujeito ao RLS).
Os testes do motor (tests/motor) não usam banco.
"""
import pytest


@pytest.fixture(scope="session")
def django_db_setup(django_db_blocker):
    from django.core.management import call_command
    from django.db import connections

    with django_db_blocker.unblock():
        with connections["owner"].cursor() as c:
            c.execute("DROP SCHEMA IF EXISTS public CASCADE")
            c.execute("CREATE SCHEMA public")
        call_command("migrate", database="owner", verbosity=0, interactive=False)
        connections["owner"].close()
