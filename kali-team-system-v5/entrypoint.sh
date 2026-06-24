#!/bin/bash
set -e

echo "Entrypoint script started"

# Wait for PostgreSQL to be available
echo "Waiting for PostgreSQL to be ready..."
until pg_isready -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB"; do
  echo "PostgreSQL is unavailable - sleeping"
  sleep 1
done

echo "PostgreSQL is up - continuing"

# Run database migrations
echo "Running database migrations..."
python -m alembic upgrade head

echo "Initializing database tables and default roles..."
python -m app.db.init_db

# Start the application
<<<<<<< HEAD:kali-team-system-v5/entrypoint.sh
echo "Starting CalangoTube API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${UVICORN_WORKERS:-1}"
=======
echo "Starting Uvicorn server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:entrypoint.sh
