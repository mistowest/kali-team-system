#!/bin/bash
set -e

# Entrypoint script for CalangoTube Docker container
# Waits for database to be ready, runs migrations, then starts the application

echo "CalangoTube Entrypoint - Starting up..."

# Wait for PostgreSQL to be ready
echo "Waiting for database to be ready..."
until pg_isready -h "${POSTGRES_SERVER:-db}" -p "${POSTGRES_PORT:-5432}" -U "${POSTGRES_USER:-postgres}"; do
  echo "Database is unavailable - sleeping"
  sleep 1
done

echo "Database is ready!"

# Run database migrations
echo "Running database migrations..."
alembic upgrade head

echo "Initializing database tables and default roles..."
python -m app.db.init_db

# Start the application
echo "Starting CalangoTube API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${UVICORN_WORKERS:-1}" --proxy-headers --forwarded-allow-ips="*"
