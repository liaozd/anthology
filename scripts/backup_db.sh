#!/bin/bash
# Snapshot the Anthology database into ./backups/, keeping the most recent 14.
# Engine-aware: SQLite -> consistent copy via the sqlite3 backup API;
# PostgreSQL -> Django dumpdata fixture (natural keys, restored with loaddata).
# The connection string never leaves the container: only the URL scheme is
# printed here to decide which path to take. Cron: see docs/deployment.md.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d_%H%M%S)

SCHEME=$(docker compose exec -T web python -c 'import os; print(os.environ.get("DATABASE_URL", "sqlite").split(":", 1)[0])')

if [[ "$SCHEME" == "sqlite" ]]; then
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
else
  OUT="backups/anthology_${STAMP}.json"
  # Natural keys keep the fixture loadable into a freshly migrated database;
  # sessions are request state, not data worth restoring.
  if ! docker compose exec -T web python manage.py dumpdata \
      --natural-foreign --natural-primary --exclude sessions --indent 2 > "$OUT"; then
    rm -f "$OUT"
    echo "ERROR: dumpdata failed; no backup written" >&2
    exit 1
  fi
fi

ls -1t backups/anthology_* 2>/dev/null | tail -n +15 | xargs rm -f 2>/dev/null || true
echo "backup written: $OUT"
