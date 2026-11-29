#!/usr/bin/env bash
# One-shot deploy: pull latest code, build the image, run the full test suite,
# then bring the single-container stack up. Health-checked on :7991.
# Usage: ./deploy.sh [--skip-tests]
set -euo pipefail
cd "$(dirname "$0")"

SKIP_TESTS=false
if [[ "${1:-}" == "--skip-tests" ]]; then
  SKIP_TESTS=true
fi

mkdir -p data

echo "==> git pull (fast-forward only; skipped when no remote is configured)"
if git rev-parse --abbrev-ref '@{upstream}' >/dev/null 2>&1; then
  git pull --ff-only
else
  echo "    (no upstream — a fresh clone already is the latest code)"
fi

echo "==> docker compose build"
docker compose build

if [[ "$SKIP_TESTS" == "false" ]]; then
  echo "==> full test suite (SQLite in-memory, does not touch live data)"
  docker compose run --rm web python manage.py test
fi

echo "==> docker compose up -d"
docker compose up -d

echo "==> health check :7991"
for i in $(seq 1 30); do
  if curl -fsS --max-time 3 http://localhost:7991/healthz/ >/dev/null 2>&1; then
    echo "deploy OK — http://localhost:7991"
    exit 0
  fi
  sleep 2
done

echo "health check FAILED — inspect 'docker compose logs web'" >&2
exit 1
