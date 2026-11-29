#!/bin/sh
set -e

# `docker compose run --rm web <cmd>` (e.g. running the test suite) must exec
# the given command instead of booting the server.
if [ "$#" -gt 0 ]; then
  exec "$@"
fi

python manage.py migrate --noinput
python manage.py sync_projects
python manage.py collectstatic --noinput

# gthread: demo pages call the gateway over loopback HTTP, so concurrent
# threads inside the same process keep the single-entry design deadlock-free.
exec gunicorn anthology.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 2 --threads 4 --worker-class gthread \
  --timeout 300
