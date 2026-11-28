import sys
import uuid
from pathlib import Path

from psycopg2.extras import Json

from .chunking import chunk_pdf
from .db import get_conn
from .embeddings import embed_document


def insert(sql, params):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)


def ingest_pdf(path: str):
    doc_id = uuid.uuid4()
    insert("INSERT INTO documents(doc_id, title, source_uri) VALUES (%s,%s,%s)",
           (str(doc_id), Path(path).name, str(Path(path).resolve())))
    print(f"Ingested {path}")
    # text chunks: one per section, tables kept whole. `page` is the first page the chunk
    # covers; every page it covers is in meta.pages.
    chunks = chunk_pdf(path)
    for chunk in chunks:
        emb = embed_document(chunk.text)
        insert(
            "INSERT INTO chunks(chunk_id, doc_id, page, section_path, text, embedding, meta) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (str(uuid.uuid4()), str(doc_id), chunk.page, chunk.section_path, chunk.text, emb,
             Json({"pages": chunk.pages}))
        )

    # Figures are not ingested until a local vision model replaces caption_vlm (M6): the
    # captioner sends page images to OpenAI, which this service must not do. The figures
    # table stays empty, so /query retrieves text only.
    print(f"  {len(chunks)} text chunks; figures skipped (no local captioner yet)")


def already_ingested(path: str) -> bool:
    # Documents are matched by file name, which is what ingest_pdf stores as the title.
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM documents WHERE title = %s LIMIT 1", (Path(path).name,))
        return cur.fetchone() is not None


if __name__ == "__main__":
    # Accepts one or more PDFs. A PDF whose file name is already in documents is
    # skipped, so re-running (e.g. `make seed`) never duplicates documents, chunks or figures.
    if len(sys.argv) < 2:
        sys.exit("usage: python -m rag.ingest_pdf <file.pdf> [more.pdf ...]")
    for pdf_path in sys.argv[1:]:
        if already_ingested(pdf_path):
            print(f"Skipping {pdf_path} (already ingested)")
            continue
        ingest_pdf(pdf_path)
