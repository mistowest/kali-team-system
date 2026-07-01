#!/bin/bash
set -euo pipefail

echo "CalangoTube Entrypoint - Starting up..."

echo "Waiting for database to be ready..."
python - <<'PY'
import asyncio
import sys

import asyncpg

from app.config.config import get_settings

async def main() -> None:
    settings = get_settings()
    dsn = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)
    for _ in range(60):
        try:
            conn = await asyncpg.connect(dsn=dsn, timeout=3)
            await conn.close()
            return
        except Exception:
            await asyncio.sleep(1)
    print("Database is unavailable after startup timeout", file=sys.stderr)
    raise SystemExit(1)

asyncio.run(main())
PY

echo "Database is ready!"

if [[ "${RUN_MIGRATIONS:-false}" == "true" ]]; then
  case "${ENVIRONMENT:-development}" in
    production|prod|staging)
      echo "RUN_MIGRATIONS=true is forbidden for production-like API containers. Use the one-off migrator service." >&2
      exit 1
      ;;
  esac
  echo "Running database migrations for single-instance non-production deployment..."
  alembic upgrade head
else
  echo "Skipping migrations. Run alembic upgrade head as a one-off release step."
fi

echo "Schema and seed data are managed by Alembic migrations only."
echo "Starting CalangoTube API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${UVICORN_WORKERS:-1}"
