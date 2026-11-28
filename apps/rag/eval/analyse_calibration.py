"""Derives candidate RAG_MIN_SCORE values from the per-request log, by the rules fixed in
eval/README.md before the run. Reads the log, the labels and the hit -> section mapping from
the database; never the HTTP responses.

Usage: python eval/analyse_calibration.py <server.log> eval/calibration_m4.json [out.json]
"""
import json
import re
import sys

from rag.db import get_conn

LINE = re.compile(
    r"correlation_id=(?P<cid>\S+) outcome=(?P<outcome>\S+) kind=(?P<kind>\S+) "
    r"doc_id=\S+ hit_id=(?P<hit>\S+) score=(?P<score>\S+) min_score=(?P<min>\S+)"
)


def load_log(path):
    rows = {}
    for line in open(path):
        m = LINE.search(line)
        if m:
            if m["cid"] in rows:
                raise SystemExit(f"duplicate correlation id {m['cid']}")
            rows[m["cid"]] = m.groupdict()
    return rows


def sections_by_hit(ids):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT chunk_id::text AS id, section_path FROM chunks WHERE chunk_id::text = ANY(%s)",
                    (list(ids),))
        return {r["id"]: r["section_path"] for r in cur.fetchall()}


def errors_at(t, pos, neg):
    false_refusals = sum(s < t for s in pos)
    false_answers = sum(s >= t for s in neg)
    return false_answers, false_refusals


def main():
    log, labels = load_log(sys.argv[1]), json.load(open(sys.argv[2]))["items"]
    missing = [i["id"] for i in labels if i["id"] not in log]
    if missing:
        raise SystemExit(f"no log line for {missing}")
    sec = sections_by_hit({log[i["id"]]["hit"] for i in labels})

    rows = []
    for item in labels:
        r = log[item["id"]]
        top = sec.get(r["hit"])
        if item["expect"] == "answer":
            label = "positive" if top in item["gold_sections"] else "negative_wrong_hit"
        else:
            label = f"negative_{item['kind']}"
        rows.append({"id": item["id"], "score": float(r["score"]), "label": label, "top_section": top,
                     "logged_min_score": r["min"], "outcome": r["outcome"]})

    pos = sorted(r["score"] for r in rows if r["label"] == "positive")
    neg = sorted(r["score"] for r in rows if r["label"] != "positive")

    grid = [round(x / 1000, 3) for x in range(0, 1001)]
    # Rule A: smallest 3-dp value strictly above every negative.
    rule_a = next(t for t in grid if all(s < t for s in neg)) if neg else 0.0
    # Rule B: fewest false answers + false refusals; ties to the higher value.
    rule_b = min(grid, key=lambda t: (sum(errors_at(t, pos, neg)), -t))
    # Rule C (adopted after M4, the user's decision): smallest 3-dp value strictly above every
    # off-topic score, and nothing more.
    off_topic = [r["score"] for r in rows if r["label"] == "negative_off_topic"]
    rule_c = next(t for t in grid if all(s < t for s in off_topic)) if off_topic else 0.0

    def summary(t):
        fa, fr = errors_at(t, pos, neg)
        return {"threshold": t, "false_answers": fa, "false_refusals": fr,
                "positives_answered": len(pos) - fr, "positives": len(pos),
                "negatives_refused": len(neg) - fa, "negatives": len(neg)}

    out = {
        "n": len(rows),
        "positives": len(pos), "negatives": len(neg),
        "by_label": {lab: sorted(r["score"] for r in rows if r["label"] == lab)
                     for lab in sorted({r["label"] for r in rows})},
        "max_negative": max(neg) if neg else None, "min_positive": min(pos) if pos else None,
        "overlap": (max(neg) >= min(pos)) if pos and neg else None,
        "rule_a": summary(rule_a), "rule_b": summary(rule_b), "rule_c": summary(rule_c),
        "set_floor_0_62": summary(0.62),
        "old_floor_0_40": summary(0.40),
        "rows": sorted(rows, key=lambda r: -r["score"]),
    }
    if len(sys.argv) > 3:
        json.dump(out, open(sys.argv[3], "w"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
