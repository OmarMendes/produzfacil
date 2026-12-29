#!/usr/bin/env bash
# Teste de restauração (faça todo mês): restaura um dump num banco TEMPORÁRIO e confere os dados.
# NUNCA restaura sobre o banco real. Uso: deploy/restaurar_teste.sh /caminho/produzfacil-XXXX.dump
set -euo pipefail
: "${PG_CONTAINER_FILTER:=produzfacil}"
: "${PG_ADMIN_USER:=postgres}"
: "${DB_TEMP:=produzfacil_restauracao_teste}"

dump="${1:?informe o arquivo .dump}"
container="$(docker ps --format '{{.Names}}' | grep -i "$PG_CONTAINER_FILTER" | grep -i -E 'db|postgres' | head -n 1 || true)"
[ -n "$container" ] || { echo "ERRO: contêiner do Postgres não encontrado" >&2; exit 1; }
[ "$DB_TEMP" != "produzfacil" ] || { echo "ERRO: banco temporário não pode ser o real" >&2; exit 1; }

docker exec "$container" psql -U "$PG_ADMIN_USER" -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS $DB_TEMP" -c "CREATE DATABASE $DB_TEMP"
# --no-owner: os papéis do banco real podem não existir no teste; o conteúdo é o que importa.
docker exec -i "$container" pg_restore -U "$PG_ADMIN_USER" -d "$DB_TEMP" --no-owner --exit-on-error < "$dump"

echo "--- contagens no banco restaurado ($DB_TEMP) ---"
docker exec "$container" psql -U "$PG_ADMIN_USER" -d "$DB_TEMP" -At -c \
  "SELECT 'empresas', count(*) FROM empresas_empresa UNION ALL SELECT 'usuarios', count(*) FROM contas_usuario UNION ALL SELECT 'movimentos', count(*) FROM estoque_movimentoestoque UNION ALL SELECT 'receitas', count(*) FROM receitas_receita"
docker exec "$container" psql -U "$PG_ADMIN_USER" -d postgres -c "DROP DATABASE $DB_TEMP"
echo "Restauração de teste OK (banco temporário removido)."
