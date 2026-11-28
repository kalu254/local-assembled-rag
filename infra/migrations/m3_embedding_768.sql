-- M3: text-embedding-3-small (1536) -> nomic-embed-text (768), for a database initialised
-- before infra/initdb/01_init.sql declared vector(768). A fresh volume needs none of this.
--
-- Refuses if any embedding is stored: a 1536-dim row cannot be cast to vector(768)
-- (measured: "expected 768 dimensions, not 1536"), and the vectors are meaningless under
-- the new model anyway. Empty the tables deliberately first, then re-ingest:
--     TRUNCATE documents CASCADE;
--
-- The HNSW indexes need no separate rebuild: ALTER COLUMN ... TYPE rebuilds dependent
-- indexes itself (measured: same names and definitions, new OIDs). Run `make db-check`
-- afterwards anyway; that is what it is for.
--
-- Usage: docker compose -f infra/docker-compose.yml exec -T db \
--          psql -U rag -d ragdb -v ON_ERROR_STOP=1 < infra/migrations/m3_embedding_768.sql
BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM chunks) OR EXISTS (SELECT 1 FROM figures) THEN
        RAISE EXCEPTION 'chunks or figures still hold rows: TRUNCATE documents CASCADE first, then re-ingest';
    END IF;
END $$;

ALTER TABLE chunks  ALTER COLUMN embedding TYPE vector(768);
ALTER TABLE figures ALTER COLUMN embedding TYPE vector(768);

COMMIT;
