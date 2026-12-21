from django.db import migrations

from apps.empresas.rls import politica_empresa


class Migration(migrations.Migration):
    dependencies = [
        ("empresas", "0002_rls"),
        ("ingredientes", "0004_embalagemcompra"),
    ]
    operations = [politica_empresa("ingredientes_embalagemcompra")]
