#!/usr/bin/env bash
# Sync the local working tree to the production VPS and run ./deploy.sh there
# (rsync -> build -> test -> up -> health check).
#
# The target host is resolved from the LOCAL ~/.ssh/config (default alias
# "anthology"), so no server address is stored in this repository. Override
# with ANTHOLOGY_SSH_HOST=<alias or user@host> when deploying from another
# machine.
#
# Server-side paths that must survive a redeploy are excluded from the sync:
# .env (secrets), ./data (live SQLite file), backups/. rsync --delete never
# touches excluded paths, so repeated runs are safe.
#
# Usage: ./deploy_remote.sh [--skip-tests]
set -euo pipefail
cd "$(dirname "$0")"

REMOTE_HOST="${ANTHOLOGY_SSH_HOST:-anthology}"
REMOTE_DIR="${ANTHOLOGY_REMOTE_DIR:-/root/docker_build/anthology}"

echo "==> rsync working tree -> ${REMOTE_HOST}:${REMOTE_DIR}"
rsync -az --delete \
  --exclude .git --exclude .venv --exclude .idea --exclude .zcode \
  --exclude .agents --exclude .vscode --exclude data --exclude backups \
  --exclude db.sqlite3 --exclude .env --exclude openspec --exclude staticfiles \
  --exclude '__pycache__' --exclude '*.pyc' --exclude .DS_Store \
  ./ "${REMOTE_HOST}:${REMOTE_DIR}/"

echo "==> remote deploy: build -> test -> up -> health check"
ARGS="${*:-}"
ssh "${REMOTE_HOST}" "cd '${REMOTE_DIR}' && ./deploy.sh ${ARGS}"
