#!/bin/sh
# Fails unless the live database carries both vector indexes that infra/initdb/01_init.sql
# declares, with the declared access method.
#
# Why this exists: initdb scripts run only once, on an empty volume, so the file says nothing
# about a database that was changed afterwards. In rag-multimodal-demo both ivfflat indexes
# were created at init and dropped after seeding; nothing logged it, and the schema file
# kept claiming they existed. Run this after `make db` and after any schema change.
#
# Usage: infra/db-check.sh [expected_method]   (default: hnsw, as 01_init.sql declares)
set -u
want="${1:-hnsw}"
compose="docker compose -f $(dirname "$0")/docker-compose.yml"

rows=$($compose exec -T db psql -U rag -d ragdb -tA -F ' ' -c "
  SELECT c.relname, am.amname
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  JOIN pg_am am ON am.oid = c.relam
  WHERE n.nspname = 'public'
    AND c.relname IN ('idx_chunks_embed', 'idx_figures_embed')") || {
  echo "FAIL  could not query the database (is 'make db' running?)"
  exit 2
}

fail=0
for idx in idx_chunks_embed idx_figures_embed; do
  got=$(printf '%s\n' "$rows" | awk -v i="$idx" '$1 == i { print $2 }')
  if [ -z "$got" ]; then
    echo "FAIL  $idx missing"
    fail=1
  elif [ "$got" != "$want" ]; then
    echo "FAIL  $idx is $got, want $want"
    fail=1
  else
    echo "ok    $idx $got"
  fi
done
exit $fail
