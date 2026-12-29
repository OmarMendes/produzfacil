#!/usr/bin/env bash
# Backup diário do PostgreSQL do ProduzFácil para o Google Drive (via rclone).
# Roda no HOST da VPS (cron), não dentro de contêiner. Veja docs/DEPLOY_EASYPANEL.md.
#
# Por que usar o administrador (postgres) e não o papel da aplicação: as tabelas têm
# Row-Level Security FORÇADO; um dump feito por usuário comum sairia vazio ou incompleto.
set -euo pipefail

: "${PG_CONTAINER_FILTER:=produzfacil}"       # parte do nome do contêiner do Postgres (docker ps)
: "${PG_ADMIN_USER:=postgres}"                # administrador do serviço Postgres
: "${DB_NAME:=produzfacil}"
: "${RCLONE_DESTINO:=gdrive:ProduzFacil-backups}"   # "remoto:pasta" criado com rclone config
: "${DIAS_LOCAL:=3}"                          # quantos dias manter cópia na VPS
: "${DIAS_REMOTO:=30}"                        # quantos dias manter no Drive
: "${PASTA_LOCAL:=/var/backups/produzfacil}"
: "${PULAR_RCLONE:=0}"                        # 1 = só gera o arquivo (testes)

agora="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$PASTA_LOCAL"
arquivo="$PASTA_LOCAL/produzfacil-$agora.dump"

container="$(docker ps --format '{{.Names}}' | grep -i "$PG_CONTAINER_FILTER" | grep -i -E 'db|postgres' | head -n 1 || true)"
if [ -z "$container" ]; then
  echo "ERRO: contêiner do Postgres não encontrado (filtro: $PG_CONTAINER_FILTER)" >&2
  exit 1
fi

# Formato custom (-Fc): compacto e restaurável com pg_restore.
docker exec "$container" pg_dump -U "$PG_ADMIN_USER" -d "$DB_NAME" -Fc > "$arquivo.parcial"
# Um dump válido tem o cabeçalho PGDMP; arquivo vazio ou truncado não passa.
if [ "$(head -c 5 "$arquivo.parcial")" != "PGDMP" ]; then
  rm -f "$arquivo.parcial"; echo "ERRO: dump inválido" >&2; exit 1
fi
mv "$arquivo.parcial" "$arquivo"
echo "Dump gerado: $arquivo ($(du -h "$arquivo" | cut -f1))"

if [ "$PULAR_RCLONE" != "1" ]; then
  rclone copy "$arquivo" "$RCLONE_DESTINO" --quiet
  rclone delete "$RCLONE_DESTINO" --min-age "${DIAS_REMOTO}d" --quiet
  echo "Enviado para $RCLONE_DESTINO"
fi

find "$PASTA_LOCAL" -name 'produzfacil-*.dump' -mtime +"$DIAS_LOCAL" -delete
echo "Backup concluído em $agora"
