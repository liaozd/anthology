#!/bin/sh
# Daily Postgres backup. Cron entry (VPS): see the README backup section.
# Keeps the most recent 14 dumps in ./backups/.
set -e
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d_%H%M%S)
OUT="backups/anthology_${STAMP}.sql"
docker compose exec -T db pg_dump -U "${POSTGRES_USER:-anthology}" "${POSTGRES_DB:-anthology}" > "$OUT"
ls -1t backups/anthology_*.sql 2>/dev/null | tail -n +15 | xargs rm -f 2>/dev/null || true
echo "backup written: $OUT"
