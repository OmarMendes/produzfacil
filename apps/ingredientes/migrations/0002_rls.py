from django.db import migrations

from apps.empresas.rls import politica_empresa


class Migration(migrations.Migration):
    dependencies = [
        ("empresas", "0002_rls"),
        ("ingredientes", "0001_initial"),
    ]
    operations = [politica_empresa("ingredientes_ingrediente")]
