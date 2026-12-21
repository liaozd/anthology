FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-editable
# gettext stays in the builder: the runtime ships compiled catalogs only.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gettext \
    && rm -rf /var/lib/apt/lists
COPY locale/ ./locale/
RUN find locale -name '*.po' -exec sh -c 'msgfmt -o "${1%.po}.mo" "$1"' _ {} \;

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"

COPY . .
# uid 1000 matches the typical first host user so the ./data bind mount
# (SQLite file) stays writable on Linux VPS deployments too.
# collectstatic runs at build time (DEBUG=0 → whitenoise manifest) so every
# container — server AND test runs — starts with a complete static manifest.
# Compiled message catalogs come from the builder: the runtime image needs no
# gettext and no manual compilemessages step.
COPY --from=builder /app/locale/ ./locale/
RUN chmod +x docker-entrypoint.sh \
    && useradd -u 1000 --create-home appuser \
    && mkdir -p /app/data \
    && DEBUG=0 python manage.py collectstatic --noinput \
    && chown -R appuser:appuser /app

USER appuser
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
