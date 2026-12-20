#!/usr/bin/env bash
# Server-side deploy: pull, back up the database, build, test, deploy, health-check.
# Usage: ./deploy.sh
set -euo pipefail
cd "$(dirname "$0")"

if [[ $# -ne 0 ]]; then
  echo "Usage: ./deploy.sh" >&2
  exit 2
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "ERROR: deploy.sh must run from a git checkout." >&2
  exit 1
fi

if ! git rev-parse --abbrev-ref '@{upstream}' >/dev/null 2>&1; then
  echo "ERROR: current branch has no upstream; configure the git clone first." >&2
  exit 1
fi

mkdir -p data backups

echo "==> git pull --ff-only"
git pull --ff-only

BACKUP_PATH=""
if docker compose ps --status running --services web | grep -qx web; then
  echo "==> database backup (engine-aware, see scripts/backup_db.sh)"
  BACKUP_OUTPUT="$(./scripts/backup_db.sh)"
  echo "$BACKUP_OUTPUT"
  BACKUP_PATH="${BACKUP_OUTPUT#backup written: }"
else
  echo "==> web is not running; skipping pre-deploy database backup"
fi

if docker image inspect anthology:latest >/dev/null 2>&1; then
  echo "==> tag current image as anthology:previous"
  docker tag anthology:latest anthology:previous
else
  echo "==> no existing anthology:latest image; rollback image will not be available"
fi

rollback() {
  echo "deploy FAILED — rolling back image" >&2
  if docker image inspect anthology:previous >/dev/null 2>&1; then
    if docker tag anthology:previous anthology:latest && \
      docker compose up -d --no-build web; then
      echo "rollback OK" >&2
    else
      echo "rollback FAILED — inspect 'docker compose logs web'" >&2
    fi
  else
    echo "No anthology:previous image is available for rollback." >&2
  fi
  echo "WARNING: container startup may have applied database migrations; image rollback does not restore the database." >&2
  if [[ -n "$BACKUP_PATH" ]]; then
    echo "Pre-deploy backup: $BACKUP_PATH" >&2
  else
    echo "No pre-deploy backup was created because web was not running." >&2
  fi
}

echo "==> docker compose build web"
if ! docker compose build web; then
  rollback
  exit 1
fi

# `compose run` inherits the service environment, DATABASE_URL included. Pin it
# to SQLite here so the suite never creates a test_* database on a production
# PostgreSQL (and keeps running in-memory, without touching live data).
echo "==> full test suite (in-memory SQLite; the production DATABASE_URL is never touched)"
if ! docker compose run --rm -e DATABASE_URL="sqlite:////tmp/deploy-tests.sqlite3" web python manage.py test; then
  rollback
  exit 1
fi

echo "==> docker compose up -d web"
if ! docker compose up -d web; then
  rollback
  exit 1
fi

echo "==> health check 127.0.0.1:7991"
for i in $(seq 1 30); do
  if curl -fsS --max-time 3 http://127.0.0.1:7991/healthz/ >/dev/null 2>&1; then
    echo "deploy OK — https://anthology.lumiq.top"
    if [[ -n "$BACKUP_PATH" ]]; then
      echo "pre-deploy backup: $BACKUP_PATH"
    fi
    exit 0
  fi
  sleep 2
done

rollback
exit 1
