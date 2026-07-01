#!/usr/bin/env bash
set -euo pipefail

read_secret_env() {
  local name="$1"
  local file_name="${name}_FILE"
  local value="${!name:-}"
  local file_value="${!file_name:-}"
  if [[ -n "$file_value" ]]; then
    value="$(<"$file_value")"
  fi
  if [[ -z "$value" ]]; then
    echo "missing required secret $name or $file_name" >&2
    exit 1
  fi
  printf -v "$name" '%s' "$value"
  export "$name"
}

: "${POSTGRES_APP_USER:?set POSTGRES_APP_USER}"
: "${POSTGRES_MIGRATION_USER:?set POSTGRES_MIGRATION_USER}"
: "${POSTGRES_DB:?set POSTGRES_DB}"
read_secret_env POSTGRES_APP_PASSWORD
read_secret_env POSTGRES_MIGRATION_PASSWORD

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  -v app_user="$POSTGRES_APP_USER" \
  -v app_password="$POSTGRES_APP_PASSWORD" \
  -v migration_user="$POSTGRES_MIGRATION_USER" \
  -v migration_password="$POSTGRES_MIGRATION_PASSWORD" \
  -v app_db="$POSTGRES_DB" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE', :'migration_user', :'migration_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'migration_user')\gexec

SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE', :'app_user', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user')\gexec

ALTER DATABASE :"app_db" OWNER TO :"migration_user";
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE :"app_db" TO :"migration_user", :"app_user";
GRANT USAGE, CREATE ON SCHEMA public TO :"migration_user";
GRANT USAGE ON SCHEMA public TO :"app_user";

SELECT format('CREATE SCHEMA IF NOT EXISTS app_audit AUTHORIZATION %I', :'migration_user')\gexec
GRANT USAGE, CREATE ON SCHEMA app_audit TO :"migration_user";
GRANT USAGE ON SCHEMA app_audit TO :"app_user";

ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA app_audit
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA public
    GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA app_audit
    GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA public
    GRANT EXECUTE ON FUNCTIONS TO :"app_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA app_audit
    GRANT EXECUTE ON FUNCTIONS TO :"app_user";
SQL
