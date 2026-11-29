#!/bin/bash
# Snapshot the SQLite database (consistent copy via the sqlite3 backup API)
# into ./backups/, keeping the most recent 14 snapshots. Cron: see README.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d_%H%M%S)
OUT="backups/anthology_${STAMP}.sqlite3"

# The web container owns the live file; take a consistent snapshot inside it.
docker compose exec -T web python -c "
import sqlite3
src = sqlite3.connect('/app/data/db.sqlite3')
dst = sqlite3.connect('/tmp/backup.sqlite3')
src.backup(dst)
dst.close()
"
docker compose cp web:/tmp/backup.sqlite3 "$OUT"
docker compose exec web rm -f /tmp/backup.sqlite3

ls -1t backups/anthology_*.sqlite3 2>/dev/null | tail -n +15 | xargs rm -f 2>/dev/null || true
echo "backup written: $OUT"
