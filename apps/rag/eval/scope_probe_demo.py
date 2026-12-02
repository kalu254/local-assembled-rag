"""Scope probe against rag-multimodal-demo, read-only (eval/SCOPE_PROBE.md).

Reads the demo's .env itself; secrets stay in this process's memory and are never printed or
written. For each question it calls the demo's live POST /query (the production path:
its embedder, its floor, gpt-4o) and, separately, recomputes the top text and figure scores
with the demo's embedder and the demo's own search SQL, read-only.

Usage: python eval/scope_probe_demo.py <demo .env> eval/scope_probe.json <out.json>
"""
import json
import sys
import time

import httpx
import psycopg2
from psycopg2.extras import RealDictCursor

TEXT_SQL = """SELECT c.chunk_id, d.title, c.page, 1 - (c.embedding <=> %s::vector) AS score
              FROM chunks c LEFT JOIN documents d ON d.doc_id = c.doc_id
              ORDER BY c.embedding <=> %s::vector LIMIT 1"""
FIG_SQL = """SELECT f.figure_id, d.title, f.page, 1 - (f.embedding <=> %s::vector) AS score
             FROM figures f LEFT JOIN documents d ON d.doc_id = f.doc_id
             ORDER BY f.embedding <=> %s::vector LIMIT 1"""


def read_env(path):
    env = {}
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    env = read_env(sys.argv[1])
    items = json.load(open(sys.argv[2]))["items"]
    embed_model = env.get("OPENAI_EMBED_MODEL", "text-embedding-3-small")
    print(f"demo settings (non-secret): embed_model={embed_model} "
          f"answer_model={env.get('ANSWER_MODEL', 'gpt-4o')} "
          f"RAG_MIN_SCORE={env.get('RAG_MIN_SCORE', '0.40 (default)')} "
          f"db={'set' if env.get('DATABASE_URL') else 'MISSING'}")
    oa = httpx.Client(base_url="https://api.openai.com/v1", timeout=60.0,
                      headers={"Authorization": f"Bearer {env['OPENAI_API_KEY']}"})
    demo = httpx.Client(base_url="http://127.0.0.1:8000", timeout=120.0)
    conn = psycopg2.connect(env["DATABASE_URL"], cursor_factory=RealDictCursor)
    conn.set_session(readonly=True)
    rows = []
    for it in items:
        t0 = time.perf_counter()
        r = demo.post("/query", json={"query": it["question"]},
                      headers={"Authorization": f"Bearer {env['RAG_API_TOKEN']}",
                               "X-Correlation-Id": it["id"]})
        secs = time.perf_counter() - t0
        body = r.json() if r.status_code == 200 else {"error": r.status_code}
        e = oa.post("/embeddings", json={"model": embed_model, "input": it["question"]})
        e.raise_for_status()
        vec = e.json()["data"][0]["embedding"]
        with conn.cursor() as cur:
            cur.execute(TEXT_SQL, (vec, vec)); top_text = cur.fetchone()
            cur.execute(FIG_SQL, (vec, vec)); top_fig = cur.fetchone()
        hits = body.get("text_hits", []) + body.get("figure_hits", [])
        rows.append({
            "id": it["id"], "status": r.status_code, "seconds": round(secs, 2),
            "answer": body.get("answer"),
            "returned_source": [{"title": h.get("title"), "page": h.get("page"),
                                 "kind": "figure" if "figure_id" in h else "text"} for h in hits],
            "top_text": {"title": top_text["title"], "page": top_text["page"],
                         "score": round(float(top_text["score"]), 3)} if top_text else None,
            "top_figure": {"title": top_fig["title"], "page": top_fig["page"],
                           "score": round(float(top_fig["score"]), 3)} if top_fig else None,
        })
        print(f"{it['id']} {r.status_code} {secs:.1f}s text={rows[-1]['top_text']} "
              f"fig={rows[-1]['top_figure']}\n    {str(body.get('answer'))[:200]!r}", flush=True)
    conn.close()
    json.dump({"run": "production stack (rag-multimodal-demo /query)", "rows": rows},
              open(sys.argv[3], "w"), indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
