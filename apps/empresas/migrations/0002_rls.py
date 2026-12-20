"""Row-Level Security das tabelas de identidade/tenant e funções de contexto."""
from django.conf import settings
from django.db import migrations


def _sql_ida(schema_editor):
    app = schema_editor.connection.ops.quote_name(settings.DATABASES["default"]["USER"])
    return [
        # --- contexto lido pelas políticas (NULL quando não definido)
        """CREATE FUNCTION app_empresa_id() RETURNS bigint LANGUAGE sql STABLE AS
           $$ SELECT NULLIF(current_setting('app.empresa_id', true), '')::bigint $$""",
        """CREATE FUNCTION app_usuario_id() RETURNS bigint LANGUAGE sql STABLE AS
           $$ SELECT NULLIF(current_setting('app.usuario_id', true), '')::bigint $$""",
        # --- vínculos: o usuário vê os seus; dentro de uma empresa, os dessa empresa
        "ALTER TABLE empresas_usuarioempresa ENABLE ROW LEVEL SECURITY",
        """CREATE POLICY ler_vinculos ON empresas_usuarioempresa FOR SELECT
           USING (usuario_id = app_usuario_id() OR empresa_id = app_empresa_id())""",
        # --- empresas: só a ativa e as em que o usuário tem vínculo. Sem INSERT/UPDATE/DELETE.
        "ALTER TABLE empresas_empresa ENABLE ROW LEVEL SECURITY",
        """CREATE POLICY ler_empresas ON empresas_empresa FOR SELECT
           USING (id = app_empresa_id()
                  OR id IN (SELECT empresa_id FROM empresas_usuarioempresa
                            WHERE usuario_id = app_usuario_id()))""",
        # --- criação atômica de empresa + vínculo de dono (única porta de entrada)
        """CREATE FUNCTION criar_empresa(p_usuario bigint, p_nome text) RETURNS bigint
           LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
           DECLARE v_id bigint;
           BEGIN
             IF p_usuario IS NULL OR p_usuario IS DISTINCT FROM app_usuario_id() THEN
               RAISE EXCEPTION 'usuario diferente do contexto da transacao';
             END IF;
             INSERT INTO empresas_empresa (nome, criada_em) VALUES (p_nome, now()) RETURNING id INTO v_id;
             INSERT INTO empresas_usuarioempresa (usuario_id, empresa_id, perfil, ativo)
               VALUES (p_usuario, v_id, 'dono', true);
             RETURN v_id;
           END $$""",
        "REVOKE ALL ON FUNCTION criar_empresa(bigint, text) FROM PUBLIC",
        f"GRANT EXECUTE ON FUNCTION criar_empresa(bigint, text) TO {app}",
    ]


def aplicar(apps, schema_editor):
    for comando in _sql_ida(schema_editor):
        schema_editor.execute(comando)


def desfazer(apps, schema_editor):
    for comando in [
        "DROP FUNCTION criar_empresa(bigint, text)",
        "DROP POLICY ler_empresas ON empresas_empresa",
        "ALTER TABLE empresas_empresa DISABLE ROW LEVEL SECURITY",
        "DROP POLICY ler_vinculos ON empresas_usuarioempresa",
        "ALTER TABLE empresas_usuarioempresa DISABLE ROW LEVEL SECURITY",
        "DROP FUNCTION app_usuario_id()",
        "DROP FUNCTION app_empresa_id()",
    ]:
        schema_editor.execute(comando)


class Migration(migrations.Migration):
    dependencies = [("empresas", "0001_initial")]
    operations = [migrations.RunPython(aplicar, desfazer)]
