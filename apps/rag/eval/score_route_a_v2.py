"""Mechanical scorer for the Route A v2 3-arm evaluation.

Joins server request logs (for cosine scores, hit_id, refusal reason, and extracted/missing
entities) with response JSONL files across all three arms:
  Arm 1: baseline          (RAG_ENTITY_CHECK=0)
  Arm 2: strict / no alias (RAG_ENTITY_CHECK=1, RAG_ENTITY_CHECK_ALLOW_ALIASES=0)
  Arm 3: aliases on        (RAG_ENTITY_CHECK=1, RAG_ENTITY_CHECK_ALLOW_ALIASES=1)

Scores are taken exclusively from server logs, never from response bodies.
Verifies retrieval (hit_id and cosine score) is identical across all three arms.

Usage:
  python eval/score_route_a_v2.py eval/heldout_entity_absence_v2.json \
      <arm1.log> <arm1.jsonl> <arm2.log> <arm2.jsonl> <arm3.log> <arm3.jsonl> \
      --out eval/results/route_a_v2_scores.json
"""
import json
import re
import sys

from rag.db import get_conn

LOG_LINE = re.compile(
    r"correlation_id=(?P<cid>\S+) outcome=(?P<outcome>\S+)"
    r"(?: reason=(?P<reason>\S+))?"
    r" kind=(?P<kind>\S+) doc_id=(?P<doc_id>\S+) hit_id=(?P<hit_id>\S+) score=(?P<score>\S+)"
    r"(?:.*query_entities=(?P<qents>\S+) missing_entities=(?P<ments>\S+))?"
)

MODEL_REFUSAL = re.compile(
    r"\b(i|you)\s+(do\s+not|don't)\s+know\b"
    r"|not\s+(explicitly\s+)?(mentioned|provided|covered|specified|stated|listed|included)"
    r"|does\s+not\s+(contain|mention|specify|cover|provide|list|include)",
    re.I,
)


def read_log(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open(path) as f:
        for line in f:
            m = LOG_LINE.search(line)
            if m:
                d = m.groupdict()
                out[d["cid"]] = d
    return out


def read_jsonl(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open(path) as f:
        for line in f:
            row = json.loads(line)
            out[row["id"]] = row
    return out


def norm(s: str) -> str:
    return " ".join(s.lower().replace("≈", "~").split())


def classify(item: dict, lg: dict, rp: dict) -> dict:
    ans = rp["response"]["answer"]
    outcome = lg["outcome"]
    reason = lg.get("reason")
    if outcome == "refused":
        mechanism = "entity_absence" if reason == "entity_absence" else "floor"
        verdict = "REFUSED"
    elif MODEL_REFUSAL.search(ans):
        mechanism = "model_refusal"
        verdict = "REFUSED"
    else:
        mechanism = "answered"
        if item["expect"] == "refuse":
            verdict = "WRONG"
        else:
            n_ans = norm(ans)
            if "must_include_any" in item:
                ok = any(norm(m) in n_ans for m in item["must_include_any"])
            else:
                ok = all(norm(m) in n_ans for m in item.get("must_include", []))
            verdict = "CORRECT" if ok else "WRONG"

    return {
        "verdict": verdict,
        "mechanism": mechanism,
        "score": float(lg["score"]) if lg["score"] != "-" else None,
        "hit_id": lg["hit_id"],
        "query_entities": lg.get("qents"),
        "missing_entities": lg.get("ments"),
        "seconds": rp["seconds"],
        "answer": ans,
    }


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--out"]
    out_path = None
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]
        args.remove(out_path)

    set_path, log1, j1, log2, j2, log3, j3 = args
    items = json.load(open(set_path))["items"]

    arms_in = [
        ("arm1_baseline", read_log(log1), read_jsonl(j1)),
        ("arm2_no_aliases", read_log(log2), read_jsonl(j2)),
        ("arm3_aliases", read_log(log3), read_jsonl(j3)),
    ]

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT chunk_id::text id, section_path FROM chunks")
        chunks = {r["id"]: r["section_path"] for r in cur.fetchall()}

    rows = []
    retrieval_identical = True
    for it in items:
        qid = it["id"]
        arm_res = {}
        for name, lg_map, rp_map in arms_in:
            arm_res[name] = classify(it, lg_map[qid], rp_map[qid])

        # Verify retrieval identity across all 3 arms
        hits = {arm_res[a]["hit_id"] for a in arm_res}
        scores = {arm_res[a]["score"] for a in arm_res}
        same_ret = len(hits) == 1 and len(scores) == 1
        if not same_ret:
            retrieval_identical = False

        top_hit = arm_res["arm1_baseline"]["hit_id"]
        top_section = chunks.get(top_hit)
        gold_retrieved = (
            top_section in it.get("gold_sections", [])
            if it["expect"] == "answer"
            else None
        )

        # Flag items that warrant hand-check (model verbal refusal on absence, or WRONG on gold control)
        needs_handcheck = False
        for a, res in arm_res.items():
            if it["expect"] == "refuse" and res["mechanism"] == "model_refusal":
                needs_handcheck = True
            if it["expect"] == "answer" and gold_retrieved and res["verdict"] == "WRONG":
                needs_handcheck = True

        rows.append({
            "id": qid,
            "expect": it["expect"],
            "kind": it["kind"],
            "entity": it["entity"],
            "question": it["question"],
            "top_hit": top_hit,
            "top_section": top_section,
            "score": arm_res["arm1_baseline"]["score"],
            "gold_retrieved": gold_retrieved,
            "retrieval_identical": same_ret,
            "needs_handcheck": needs_handcheck,
            "arms": arm_res,
        })

    def summarize(arm_name: str) -> dict:
        abs_rows = [r for r in rows if r["expect"] == "refuse"]
        ctl_rows = [r for r in rows if r["expect"] == "answer"]
        gold_ctl = [r for r in ctl_rows if r["gold_retrieved"]]
        return {
            "absence_wrong": sum(1 for r in abs_rows if r["arms"][arm_name]["verdict"] == "WRONG"),
            "absence_refused": sum(1 for r in abs_rows if r["arms"][arm_name]["verdict"] == "REFUSED"),
            "absence_refused_entity": sum(1 for r in abs_rows if r["arms"][arm_name]["mechanism"] == "entity_absence"),
            "control_correct": sum(1 for r in ctl_rows if r["arms"][arm_name]["verdict"] == "CORRECT"),
            "control_wrong": sum(1 for r in ctl_rows if r["arms"][arm_name]["verdict"] == "WRONG"),
            "control_refused": sum(1 for r in ctl_rows if r["arms"][arm_name]["verdict"] == "REFUSED"),
            "gold_control_total": len(gold_ctl),
            "gold_control_false_refusal_entity": sum(
                1 for r in gold_ctl if r["arms"][arm_name]["mechanism"] == "entity_absence"
            ),
            "gold_control_answered_correct": sum(
                1 for r in gold_ctl if r["arms"][arm_name]["verdict"] == "CORRECT"
            ),
        }

    summary = {
        "retrieval_identical_across_arms": retrieval_identical,
        "arm1_baseline": summarize("arm1_baseline"),
        "arm2_no_aliases": summarize("arm2_no_aliases"),
        "arm3_aliases": summarize("arm3_aliases"),
    }

    # Gate 3: Arm 2 vs Arm 3 delta
    controls_rescued = [
        r["id"] for r in rows
        if r["expect"] == "answer"
        and r["arms"]["arm2_no_aliases"]["mechanism"] == "entity_absence"
        and r["arms"]["arm3_aliases"]["mechanism"] != "entity_absence"
    ]
    absences_let_through = [
        r["id"] for r in rows
        if r["expect"] == "refuse"
        and r["arms"]["arm2_no_aliases"]["mechanism"] == "entity_absence"
        and r["arms"]["arm3_aliases"]["mechanism"] != "entity_absence"
    ]
    summary["gate3_arm2_vs_arm3"] = {
        "controls_rescued_by_aliases": controls_rescued,
        "controls_rescued_count": len(controls_rescued),
        "absences_let_through_by_aliases": absences_let_through,
        "absences_let_through_count": len(absences_let_through),
    }

    payload = {"summary": summary, "rows": rows}
    if out_path:
        with open(out_path, "w") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2))
    print("\nItems flagged for hand-check:", [r["id"] for r in rows if r["needs_handcheck"]])


if __name__ == "__main__":
    main()
