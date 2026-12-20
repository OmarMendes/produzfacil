from django.db import migrations

from apps.empresas.rls import politica_empresa


class Migration(migrations.Migration):
    dependencies = [
        ("empresas", "0002_rls"),
        ("receitas", "0001_initial"),
    ]
    operations = [
        politica_empresa("receitas_receita"),
        politica_empresa("receitas_versaoreceita"),
        politica_empresa("receitas_itemreceita"),
    ]
