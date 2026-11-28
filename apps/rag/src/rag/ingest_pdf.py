import sys
import uuid
from pathlib import Path

from psycopg2.extras import Json

from .chunking import chunk_pdf
from .db import get_conn
from .embeddings import embed_document


# rag-multimodal-demo's database (infra project "infra", host port 5433) is the control. It must
# never receive a document from this project, and a real document must never go anywhere
# near the demo, whose own ingest sends every chunk and figure to OpenAI.
DEMO_DB_PORT = "5433"


def _refuse_demo_database() -> None:
    with get_conn() as conn:
        port = str(conn.get_dsn_parameters().get("port"))
    if port == DEMO_DB_PORT:
        raise SystemExit(f"Refusing to ingest: DATABASE_URL points at port {port}, the "
                         "rag-multimodal-demo control database.")


def ingest_pdf(path: str):
    # Text chunks: one per section, tables kept whole. `page` is the first page the chunk
    # covers; every page it covers is in meta.pages.
    #
    # Every chunk is embedded before anything is written, and the document row and its
    # chunks go in one transaction. Previously the document row was inserted first, so a
    # failed embedding left a document with no chunks that already_ingested then skipped
    # on every later run: an empty document that looked ingested.
    skipped: list[str] = []
    chunks = chunk_pdf(path, skipped=skipped)
    for msg in skipped:
        print(f"WARNING SKIPPED TABLE: {msg}", file=sys.stderr)
    vectors = [embed_document(chunk.text) for chunk in chunks]

    doc_id = uuid.uuid4()
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO documents(doc_id, title, source_uri) VALUES (%s,%s,%s)",
                    (str(doc_id), Path(path).name, str(Path(path).resolve())))
        for chunk, emb in zip(chunks, vectors):
            cur.execute(
                "INSERT INTO chunks(chunk_id, doc_id, page, section_path, text, embedding, meta) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), str(doc_id), chunk.page, chunk.section_path, chunk.text,
                 emb, Json({"pages": chunk.pages, "has_table": chunk.has_table}))
            )
    print(f"Ingested {path}")

    # Figures are not ingested. The OpenAI captioner was removed (M7); how figures should be
    # handled is open, since the scope probe showed a gpt-4o caption of the fee table carrying
    # its numbers without the context that marks them domestic. The figures table stays empty,
    # so /query retrieves text only.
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
    _refuse_demo_database()
    for pdf_path in sys.argv[1:]:
        if already_ingested(pdf_path):
            print(f"Skipping {pdf_path} (already ingested)")
            continue
        ingest_pdf(pdf_path)
