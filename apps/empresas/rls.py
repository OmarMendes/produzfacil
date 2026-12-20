from django.db import migrations


def politica_empresa(tabela):
    """Migração RunSQL: RLS por empresa_id, ligada e FORÇADA (vale até para o dono da tabela).

    Sem empresa no contexto, app_empresa_id() é NULL e nenhuma linha é visível.
    """
    return migrations.RunSQL(
        sql=[
            f"ALTER TABLE {tabela} ENABLE ROW LEVEL SECURITY",
            f"ALTER TABLE {tabela} FORCE ROW LEVEL SECURITY",
            f"CREATE POLICY isolamento_empresa ON {tabela} "
            f"USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())",
        ],
        reverse_sql=[
            f"DROP POLICY isolamento_empresa ON {tabela}",
            f"ALTER TABLE {tabela} NO FORCE ROW LEVEL SECURITY",
            f"ALTER TABLE {tabela} DISABLE ROW LEVEL SECURITY",
        ],
    )
