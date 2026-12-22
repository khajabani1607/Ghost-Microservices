#!/bin/bash
# Runs once, on first boot of the postgres container (docker-entrypoint-initdb.d convention).
# Each microservice gets its own logical database on the shared Postgres instance —
# no service ever queries across a database boundary. (orders-service uses MongoDB instead.)
set -e

for db in ghost payments inventory; do
  echo "Creating database '$db' owned by '$POSTGRES_USER'"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE $db OWNER $POSTGRES_USER'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$db')\gexec
EOSQL
done
