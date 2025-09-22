# Backend Docker Deployment Guide

## Overview
- `docker-compose.yml` defines the `backend` service and the `db` (PostgreSQL) service.
- `backend/Dockerfile` packages the FastAPI app to run under uvicorn with multiple workers.
- `backend/scripts/start.sh` handles Alembic migrations before launching the app.
- Concurrency is controlled via `BACKEND_WORKERS` (defaults to 4) and SQLAlchemy connection pool settings.

## Prerequisites
- Docker 24+
- docker compose v2
- (Recommended) Linux host or cloud VM

## Setup Steps
1. Copy `backend/.env.example` to `backend/.env`.
2. Set `DATABASE_URL` to `postgresql://app:app@db:5432/wbreport` or your production DSN.
3. For production, set `ENVIRONMENT=production`, `DEBUG=false`, `BACKEND_RELOAD=false`, and increase `BACKEND_WORKERS` if needed.
4. Add OpenAI/Anthropic/Langfuse keys and other secrets to `.env`.

## Run
```bash
docker compose up -d --build
```
- Alembic migrations will keep retrying until they succeed; uvicorn then starts with four workers.
- Tail logs with `docker compose logs -f backend`.

## Operations
- Check schema version: `docker compose exec backend alembic current`
- Update images: `docker compose pull && docker compose up -d --build`
- Stop stack: `docker compose down`

## Scaling Tips
- Increase `BACKEND_WORKERS`, `DATABASE_POOL_SIZE`, and `DATABASE_MAX_OVERFLOW` as concurrency grows.
- PDF uploads/parsing stay async via `aiofiles` and `asyncio.to_thread`, protecting the event loop.
- Upload and processed artifacts persist in the `backend_uploads` and `backend_processed` volumes.

## Monitoring / Health
- Postgres status: `docker compose exec db psql -U app -d wbreport -c "select count(*) from reports"`
- Health endpoint: `https://<backend-host>/health`
- Recent logs: `docker compose logs --since 10m backend`
