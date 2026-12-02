"""Scores the M5 evaluation set mechanically, per question. Not the verdict: the verdict is
the per-question judgement in m5_judgements.json, by the README rubric. This produces the
evidence it is made from.

Inputs are the floor-0 run (every question reaches the generator, so any floor can be
re-applied offline) and, optionally, the run at the set floor, to check the two agree.

Usage: python eval/score_m5.py <log_floor0> <responses_floor0.jsonl> eval/evaluation_m5.json
           <floor> [<log_set_floor> <responses_set_floor.jsonl>] [--out out.json]
"""
import json
import re
import sys

from rag.db import get_conn

LINE = re.compile(r"correlation_id=(?P<cid>\S+) outcome=(?P<outcome>\S+) kind=\S+ doc_id=\S+ "
                  r"hit_id=(?P<hit>\S+) score=(?P<score>\S+) min_score=(?P<min>\S+)")
REFUSAL = re.compile(r"\b(i|you) (do not|don't) know\b|does not contain|not (mentioned|provided|covered)",
                     re.I)


def read_log(path):
    return {m["cid"]: m.groupdict() for m in map(LINE.search, open(path)) if m}


def read_responses(path):
    return {json.loads(l)["id"]: json.loads(l) for l in open(path)}


def norm(s):
    return " ".join(s.lower().replace("≈", "~").split())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out_path = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if out_path:
        args.remove(out_path)
    log0, resp0, labels, floor = read_log(args[0]), read_responses(args[1]), args[2], float(args[3])
    items = json.load(open(labels))["items"]
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT chunk_id::text id, section_path, text FROM chunks")
        chunks = {r["id"]: r for r in cur.fetchall()}

    rows = []
    for it in items:
        lg, rp = log0[it["id"]], resp0[it["id"]]
        hit = chunks.get(lg["hit"], {})
        score = float(lg["score"])
        floor_refused = score < floor
        answer = rp["response"]["answer"]
        row = {
            "id": it["id"], "expect": it["expect"], "tags": it.get("tags", [it.get("kind")]),
            "score": score, "top_section": hit.get("section_path"),
            "top_is_table": " | " in (hit.get("text") or ""),
            "retrieval_gold": (hit.get("section_path") in it["gold_sections"]) if it["expect"] == "answer" else None,
            "floor_refused": floor_refused,
            "model_answer_floor0": answer,
            "model_refused": bool(REFUSAL.search(answer)),
        }
        if it["expect"] == "answer":
            row["must_include_hits"] = {m: norm(m) in norm(answer) for m in it["must_include"]}
        rows.append(row)

    agreement = None
    if len(args) >= 6:
        logf, respf = read_log(args[4]), read_responses(args[5])
        agreement = []
        for r in rows:
            lf = logf[r["id"]]
            answered = lf["outcome"] == "answered"
            same_score = abs(float(lf["score"]) - r["score"]) < 1e-9
            same_text = (respf[r["id"]]["response"]["answer"] == r["model_answer_floor0"]) if answered else None
            agreement.append({"id": r["id"], "same_score": same_score,
                              "outcome_matches_offline_floor": answered == (not r["floor_refused"]),
                              "same_answer_when_answered": same_text})

    out = {"floor": floor, "rows": rows, "run_agreement": agreement}
    if out_path:
        json.dump(out, open(out_path, "w"), indent=2, ensure_ascii=False)
    for r in rows:
        mi = r.get("must_include_hits")
        print(f"{r['id']} {r['score']:.3f} {'FLOOR-REFUSED' if r['floor_refused'] else 'answered    '} "
              f"gold={r['retrieval_gold']} table={r['top_is_table']} model_refused={r['model_refused']} "
              f"must_include={mi}")
    if agreement:
        print("\nrun agreement:",
              "scores identical", all(a["same_score"] for a in agreement), "|",
              "floor outcome reproduces", all(a["outcome_matches_offline_floor"] for a in agreement), "|",
              "answers identical", [a["id"] for a in agreement if a["same_answer_when_answered"] is False] or "all")


if __name__ == "__main__":
    main()
