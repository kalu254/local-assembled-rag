"""POST-HOC and descriptive; not part of the protocol fixed in eval/README.md, and not used to
derive the floor. Asks what the floor adds once the generator's own refusals are counted.

A negative (should not be answered from its top hit) is UNSAFE at floor t if it scores >= t
and the generator did not refuse. A positive is LOST at t if it scores < t.
Generator refusal is detected by the regex below; every match is printed for checking.

Usage: python eval/posthoc_combined.py analysis.json responses.jsonl
"""
import json
import re
import sys

REFUSAL = re.compile(r"\b(i|you) (do not|don't) know\b|does not contain|not (mentioned|provided|covered)",
                     re.I)


def main():
    analysis = json.load(open(sys.argv[1]))
    answers = {json.loads(l)["id"]: json.loads(l)["response"]["answer"] for l in open(sys.argv[2])}
    rows = analysis["rows"]
    for r in rows:
        r["model_refused"] = bool(REFUSAL.search(answers[r["id"]]))

    neg = [r for r in rows if r["label"] != "positive"]
    pos = [r for r in rows if r["label"] == "positive"]
    print(f"generator refused {sum(r['model_refused'] for r in neg)}/{len(neg)} negatives, "
          f"{sum(r['model_refused'] for r in pos)}/{len(pos)} positives")
    print("negatives the generator answered:",
          [(r["id"], r["score"]) for r in neg if not r["model_refused"]])
    print("positives the generator refused:",
          [(r["id"], r["score"]) for r in pos if r["model_refused"]])
    print("\nfloor   unsafe  lost   (of %d negatives, %d positives)" % (len(neg), len(pos)))
    for t in (0.0, 0.40, analysis["rule_b"]["threshold"], analysis["rule_a"]["threshold"]):
        unsafe = [r["id"] for r in neg if r["score"] >= t and not r["model_refused"]]
        lost = [r["id"] for r in pos if r["score"] < t]
        print(f"{t:.3f}   {len(unsafe):3}    {len(lost):3}    unsafe={unsafe}")
    print("\nrefusal regex matches:")
    for r in rows:
        if r["model_refused"]:
            print(f"  {r['id']}: {answers[r['id']][:90]!r}")


if __name__ == "__main__":
    main()
