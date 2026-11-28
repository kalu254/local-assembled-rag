CREATE
EXTENSION IF NOT EXISTS vector;

-- Documents
CREATE TABLE IF NOT EXISTS documents
(
    doc_id UUID PRIMARY KEY,
    title TEXT,
    source_uri TEXT,
    ingested_at TIMESTAMP DEFAULT now()
);

-- Text chunks
CREATE TABLE IF NOT EXISTS chunks (
                                      chunk_id UUID PRIMARY KEY,
                                      doc_id UUID REFERENCES documents(doc_id) ON DELETE CASCADE,
    page INT,
    section_path TEXT,
    text TEXT,
    embedding vector(1536),
    meta JSONB
    );
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
-- HNSW, not ivfflat. ivfflat trains its list centroids on the rows present at build time;
-- built here, on an empty table, it has none (init printed "ivfflat index created with little
-- data"). Measured on the 22-chunk synthetic corpus at ivfflat.probes = 1, five rebuilds:
-- 4-8 of 35 nearest-neighbour queries returned no row and 24-29 of 35 the right top hit.
-- A zero-row search is a refusal in /query, so the service declined answerable questions.
-- HNSW has no training phase and grows correctly from empty: 35/35 in three rebuilds.
-- At this size the planner prefers a sequential scan over HNSW; that is correct, leave it.
-- This file runs only on an empty volume, so `make db-check` proves the live database matches.
CREATE INDEX IF NOT EXISTS idx_chunks_embed ON chunks USING hnsw (embedding vector_cosine_ops);
-- Figures (image-derived)
CREATE TABLE IF NOT EXISTS figures (
                                       figure_id UUID PRIMARY KEY,
                                       doc_id UUID REFERENCES documents(doc_id) ON DELETE CASCADE,
    page INT,
    bbox TEXT,
    caption_short TEXT,
    caption_dense TEXT,
    ocr_text TEXT,
    thumb_uri TEXT,
    embedding vector(1536),
    meta JSONB
    );
CREATE INDEX IF NOT EXISTS idx_figures_doc ON figures(doc_id);
CREATE INDEX IF NOT EXISTS idx_figures_embed ON figures USING hnsw (embedding vector_cosine_ops);