from django.conf import settings
from django.db import migrations


def aplicar(apps, schema_editor):
    app = schema_editor.connection.ops.quote_name(settings.DATABASES["default"]["USER"])
    schema_editor.execute(
        """CREATE FUNCTION adicionar_vinculo(p_empresa bigint, p_usuario bigint, p_perfil text)
           RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
           BEGIN
             IF p_perfil NOT IN ('dono', 'funcionario') THEN
               RAISE EXCEPTION 'perfil invalido';
             END IF;
             IF NOT EXISTS (SELECT 1 FROM empresas_usuarioempresa
                            WHERE usuario_id = app_usuario_id() AND empresa_id = p_empresa
                              AND perfil = 'dono' AND ativo) THEN
               RAISE EXCEPTION 'somente o dono da empresa pode adicionar usuarios';
             END IF;
             INSERT INTO empresas_usuarioempresa (usuario_id, empresa_id, perfil, ativo)
               VALUES (p_usuario, p_empresa, p_perfil, true);
           END $$"""
    )
    schema_editor.execute("REVOKE ALL ON FUNCTION adicionar_vinculo(bigint, bigint, text) FROM PUBLIC")
    schema_editor.execute(f"GRANT EXECUTE ON FUNCTION adicionar_vinculo(bigint, bigint, text) TO {app}")


def desfazer(apps, schema_editor):
    schema_editor.execute("DROP FUNCTION adicionar_vinculo(bigint, bigint, text)")


class Migration(migrations.Migration):
    dependencies = [("empresas", "0002_rls")]
    operations = [migrations.RunPython(aplicar, desfazer)]
