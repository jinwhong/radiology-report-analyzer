#!/usr/bin/env bash

set -euo pipefail

cd /app

if [[ -z "${PYTHONPATH:-}" ]]; then
  export PYTHONPATH="/app"
elif [[ ":${PYTHONPATH}:" != *":/app:"* ]]; then
  export PYTHONPATH="${PYTHONPATH}:/app"
fi

if [[ -n "${DATABASE_URL:-}" ]]; then
  echo "Waiting for database to become available..."
  until python3 - <<'PY'
import asyncio

from database import init_db

async def main():
    await init_db(create_schema=True)

asyncio.run(main())
PY
  do
    echo "Database not ready yet, retrying in 3 seconds..."
    sleep 3
  done
fi

CELERY_LOG_LEVEL=${CELERY_LOG_LEVEL:-info}
if [[ -z "${CELERY_LOG_LEVEL}" ]]; then
  CELERY_LOG_LEVEL=info
fi

CELERY_WORKER_CONCURRENCY=${CELERY_WORKER_CONCURRENCY:-1}
if [[ -z "${CELERY_WORKER_CONCURRENCY}" ]]; then
  CELERY_WORKER_CONCURRENCY=1
fi

if [[ $(id -u) -eq 0 ]]; then
  if [[ "${CELERY_RESULT_SERIALIZER:-json}" == "pickle" ]]; then
    echo "Celery worker running as root with pickle serializer; exporting C_FORCE_ROOT=1 (dev use only)."
    export C_FORCE_ROOT=1
  fi
fi

exec celery \
  -A celery_app.celery_app worker \
  --loglevel "${CELERY_LOG_LEVEL}" \
  --concurrency "${CELERY_WORKER_CONCURRENCY}" \
  -Q translation

