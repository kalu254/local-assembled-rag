from .db import get_conn


def search_text(query_vec: list[float], k: int = 1):
    """Nearest text chunks, best first, with their document title.

    Returns the raw cosine similarity as `score`. The minimum-similarity cut-off is applied
    by the caller, not here, so a rejected candidate's score can still be logged.
    """
    sql = """
          SELECT c.chunk_id, c.doc_id, d.title, c.page, c.section_path, c.text,
                 COALESCE((c.meta->>'has_table')::boolean, false) AS has_table,
                 1 - (c.embedding <=> %s::vector) AS score
          FROM chunks c
          LEFT JOIN documents d ON d.doc_id = c.doc_id
          ORDER BY c.embedding <=> %s::vector
          LIMIT %s
          """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (query_vec, query_vec, k))
        return cur.fetchall()


def search_figures(query_vec: list[float], k: int = 1):
    """Nearest figures, best first, with their document title. See search_text."""
    sql = """
          SELECT f.figure_id, f.doc_id, d.title, f.page, f.caption_dense, f.thumb_uri,
                 false AS has_table,
                 1 - (f.embedding <=> %s::vector) AS score
          FROM figures f
          LEFT JOIN documents d ON d.doc_id = f.doc_id
          ORDER BY f.embedding <=> %s::vector
          LIMIT %s
          """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (query_vec, query_vec, k))
        return cur.fetchall()
