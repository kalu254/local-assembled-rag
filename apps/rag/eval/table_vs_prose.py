"""Do pipe-delimited table chunks score lower against natural-language questions than prose?

1. Observational: top-hit scores of correctly retrieved questions (top hit in gold_sections),
   grouped by whether that chunk contains a table. Both sets.
2. Controlled: for each such table chunk, re-render ONLY its table rows as sentences
   ("<first cell>: <header 2> <cell 2>; <header 3> <cell 3>.") and embed both renderings;
   compare each question's cosine against the two. Same content, same query, format only.
   Calls the local embedder; writes nothing to the database.

Usage: python eval/table_vs_prose.py <analysis.json from analyse_calibration> <m5_scores.json>
"""
import json
import statistics as st
import sys

from rag.db import get_conn
from rag.embeddings import embed_document, embed_query


def as_sentences(text: str) -> str:
    out = []
    for block in text.split("\n\n"):
        lines = block.splitlines()
        if len(lines) > 1 and all(" | " in l for l in lines):
            header = [h.strip() for h in lines[0].split(" | ")]
            for line in lines[1:]:
                cells = [c.strip() for c in line.split(" | ")]
                rest = "; ".join(f"{h} {c}" for h, c in zip(header[1:], cells[1:]))
                out.append(f"{cells[0]}: {rest}.")
        else:
            out.append(block)
    return "\n\n".join(out)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))  # vectors are L2-normalised


def summary(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median": round(st.median(xs), 3), "mean": round(st.mean(xs), 3),
            "min": xs[0], "max": xs[-1]} if xs else {"n": 0}


def main():
    calib = json.load(open(sys.argv[1]))["rows"]
    evals = json.load(open(sys.argv[2]))["rows"]
    questions = {i["id"]: i["question"] for f in ("eval/calibration_m4.json", "eval/evaluation_m5.json")
                 for i in json.load(open(f))["items"]}
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT section_path, text FROM chunks")
        text_by_section = {r["section_path"]: r["text"] for r in cur.fetchall()}

    hits = [(r["id"], r["score"], r["top_section"]) for r in calib if r["label"] == "positive"]
    hits += [(r["id"], r["score"], r["top_section"]) for r in evals if r.get("retrieval_gold")]
    table = [(i, s, sec) for i, s, sec in hits if " | " in text_by_section[sec]]
    prose = [(i, s, sec) for i, s, sec in hits if " | " not in text_by_section[sec]]
    print("1. observational, correct top hits")
    print("   table chunks:", summary([s for _, s, _ in table]))
    print("   prose chunks:", summary([s for _, s, _ in prose]))

    print("\n2. controlled: same chunk, table rendered as pipes vs as sentences")
    doc_vecs = {}
    for _, _, sec in table:
        if sec not in doc_vecs:
            t = text_by_section[sec]
            doc_vecs[sec] = (embed_document(t), embed_document(as_sentences(t)))
    diffs = []
    for qid, logged, sec in table:
        q = embed_query(questions[qid])
        pipe, sent = dot(q, doc_vecs[sec][0]), dot(q, doc_vecs[sec][1])
        diffs.append(sent - pipe)
        print(f"   {qid:6} pipe {pipe:.3f} (logged {logged:.3f})  sentences {sent:.3f}  "
              f"diff {sent - pipe:+.3f}  {sec}")
    print("   sentences minus pipes:", summary([round(d, 3) for d in diffs]),
          f"| higher as sentences: {sum(d > 0 for d in diffs)}/{len(diffs)}")


if __name__ == "__main__":
    main()
