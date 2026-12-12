#!/bin/sh
set -eu

psql --set=ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  --set=test_db="$POSTGRES_TEST_DB" \
  --set=mcp_user="$MCP_DB_USER" \
  --set=mcp_runtime_user="$MCP_RUNTIME_DB_USER" \
  --set=mcp_password="$MCP_DB_PASSWORD" <<'SQL'
SELECT format('CREATE DATABASE %I', :'test_db')
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'test_db') \gexec

SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'mcp_user', :'mcp_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'mcp_user') \gexec

SELECT format(
  'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS',
  :'mcp_runtime_user', :'mcp_password'
)
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'mcp_runtime_user') \gexec

SELECT format('ALTER ROLE %I SET default_transaction_read_only = on', :'mcp_runtime_user') \gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'mcp_user') \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'mcp_runtime_user') \gexec
SQL

