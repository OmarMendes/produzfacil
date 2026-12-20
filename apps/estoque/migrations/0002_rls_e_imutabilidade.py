from django.db import migrations

from apps.empresas.rls import politica_empresa

FUNCAO = """
CREATE FUNCTION movimento_estoque_imutavel() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'movimento de estoque nao pode ser apagado';
  END IF;
  -- Única alteração permitida: preencher o custo de uma compra lançada sem custo (D10).
  IF OLD.custo_unitario IS NULL AND NEW.custo_unitario IS NOT NULL
     AND (to_jsonb(NEW) - 'custo_unitario') = (to_jsonb(OLD) - 'custo_unitario') THEN
    RETURN NEW;
  END IF;
  RAISE EXCEPTION 'movimento de estoque e imutavel';
END $$
"""


class Migration(migrations.Migration):
    dependencies = [
        ("empresas", "0002_rls"),
        ("estoque", "0001_initial"),
    ]
    operations = [
        politica_empresa("estoque_movimentoestoque"),
        migrations.RunSQL(
            sql=[
                FUNCAO,
                "CREATE TRIGGER movimento_imutavel BEFORE UPDATE OR DELETE ON estoque_movimentoestoque "
                "FOR EACH ROW EXECUTE FUNCTION movimento_estoque_imutavel()",
            ],
            reverse_sql=[
                "DROP TRIGGER movimento_imutavel ON estoque_movimentoestoque",
                "DROP FUNCTION movimento_estoque_imutavel()",
            ],
        ),
    ]
