#!/usr/bin/env bash
set -euo pipefail

cd /app

if [[ -n "${DATABASE_URL:-}" ]]; then
  echo "Waiting for database migrations to run..."
  until alembic upgrade head; do
    echo "Alembic migration failed, retrying in 3 seconds..."
    sleep 3
  done
fi

exec uvicorn app.main:app   --host 0.0.0.0   --port "${BACKEND_PORT:-8000}"   --workers "${BACKEND_WORKERS:-4}"   --log-level "${BACKEND_LOG_LEVEL:-info}"
