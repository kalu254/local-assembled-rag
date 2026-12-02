"""Post-ingest verification for ONE document, against the local database only. Read-only.

Prints what actually landed: the document row, every chunk (section path, pages, has_table,
size), and the full text of every table chunk, plus any chunk matching an optional needle.
A document row with nothing useful behind it is the failure this exists to catch.

Usage: python intake/verify_ingest.py <document title> [needle]
"""
import sys

from rag.db import get_conn

title = sys.argv[1]
needle = sys.argv[2].lower() if len(sys.argv) > 2 else None
with get_conn() as conn, conn.cursor() as cur:
    dsn = conn.get_dsn_parameters()
    print(f"database: {dsn.get('dbname')} at {dsn.get('host')}:{dsn.get('port')} (client side)")
    cur.execute("SELECT doc_id, title, source_uri, ingested_at FROM documents WHERE title = %s", (title,))
    docs = cur.fetchall()
    print("document rows:", len(docs))
    for d in docs:
        cur.execute("SELECT section_path, page, meta, text, vector_dims(embedding) dims FROM chunks "
                    "WHERE doc_id = %s ORDER BY page, section_path", (d["doc_id"],))
        rows = cur.fetchall()
        print(f"chunks: {len(rows)}; with tables: {sum(bool(r['meta'].get('has_table')) for r in rows)}; "
              f"null section_path: {sum(r['section_path'] is None for r in rows)}; dims {set(r['dims'] for r in rows)}")
        for r in rows:
            print(f"  [{'T' if r['meta'].get('has_table') else ' '}] p{r['meta'].get('pages')} "
                  f"{len(r['text'].split()):>4}w  {r['section_path']}")
        for r in rows:
            if r["meta"].get("has_table") or (needle and needle in r["text"].lower()):
                print(f"\n----- {r['section_path']} {r['meta'].get('pages')}\n{r['text']}")
        cur.execute("SELECT count(*) n FROM figures WHERE doc_id = %s", (d["doc_id"],))
        print("\nfigures:", cur.fetchone()["n"], "(figures are not ingested)")
