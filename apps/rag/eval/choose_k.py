"""Chooses k for multi-source retrieval on the CALIBRATION set, by the rule in MULTISOURCE.md:
the smallest k <= 5 that reaches the maximum recall over k <= 5. Retrieval only.

Also reports, per k, how many of the extra sources clear the 0.62 per-source filter, since
that bounds how many sources a query can actually carry.
"""
import json

from rag.embeddings import embed_query
from rag.retrieval import search_text

FLOOR = 0.62
items = [i for i in json.load(open("eval/calibration_m4.json"))["items"] if i["expect"] == "answer"]
ranks, above = [], {k: [] for k in range(1, 11)}
for it in items:
    hits = search_text(embed_query(it["question"]), k=10)
    secs = [h["section_path"] for h in hits]
    rank = next((n for n, s in enumerate(secs, 1) if s in it["gold_sections"]), None)
    ranks.append(rank)
    for k in range(1, 11):
        above[k].append(sum(h["score"] >= FLOOR for h in hits[:k]))

recall = {k: sum(r is not None and r <= k for r in ranks) for k in range(1, 11)}
best = max(recall[k] for k in range(1, 6))
K = min(k for k in range(1, 6) if recall[k] == best)
print(f"answerable calibration questions: {len(items)}")
print("k  recall  (of which newly reached)  mean sources >= 0.62")
for k in range(1, 11):
    new = recall[k] - recall.get(k - 1, 0)
    print(f"{k:<2} {recall[k]:>3}/{len(items)}  (+{new})  {sum(above[k]) / len(items):.2f}")
print("not reached in top 10:", [i["id"] for i, r in zip(items, ranks) if r is None])
print(f"K = {K}  (rule: smallest k <= 5 at the max recall over k <= 5, which is {best})")
json.dump({"ranks": dict(zip([i["id"] for i in items], ranks)), "recall": recall, "K": K},
          open("eval/results/ms_choose_k.json", "w"), indent=2)
