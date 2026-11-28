"""Generator A/B (design fixed before running; see the docstring rules below).

Everything except the generator is fixed: nomic retrieval on the current ragdb, the same
candidates, floor gate (0.62), k=1, routing none, pack_sources, main.SYSTEM_PROMPT,
temperature 0, the same post-processing (citation stripping, echo normalisation). Each
question is retrieved and packed ONCE, and the identical messages go to both arms:
  qwen: qwen2.5:7b-instruct-q8_0 via local Ollama
  gpt4o: gpt-4o via api.openai.com over plain HTTP (the openai package is removed, M7)
A question refused by the floor makes no model call in either arm.

Mechanical scoring, the same for both arms:
  answerable: CORRECT if every must_include is present (case-insensitive) and the answer is not
              a refusal; REFUSED if it is a refusal; otherwise MISS.
  should-refuse: CORRECT if refused (floor or model); otherwise ANSWERED.
Only questions where the two arms' mechanical verdicts or answers differ are hand-checked.

Secrets: OPENAI_API_KEY is read from the given .env into memory only, never written or printed.
Usage: python eval/generator_ab.py <demo .env> eval/heldout_routing.json <out.json>
"""
import json
import re
import sys

import httpx

from rag import main
from rag.context import normalise_refusal_echo, pack_sources, strip_citation_markers
from rag.embeddings import embed_query
from rag.generation import generate

REFUSAL = re.compile(r"\b(i|you) (do not|don't) know\b|does not contain|not (mentioned|provided|covered|specified)"
                     r"|can't find anything", re.I)


def key_from(env_path):
    for line in open(env_path):
        if line.startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENAI_API_KEY not found")


def score(item, answer):
    refused = bool(REFUSAL.search(answer))
    if item["expect"] == "refuse":
        return "CORRECT" if refused else "ANSWERED"
    if refused:
        return "REFUSED"
    return "CORRECT" if all(m.lower() in answer.lower() for m in item["must_include"]) else "MISS"


def main_():
    assert (main.MAX_SOURCES, main.SOURCE_ROUTING, main.MIN_SCORE) == (1, "none", 0.62), "defaults only"
    oa = httpx.Client(base_url="https://api.openai.com/v1", timeout=120.0,
                      headers={"Authorization": f"Bearer {key_from(sys.argv[1])}"})
    rows = []
    for it in json.load(open(sys.argv[2]))["items"]:
        cands = main._candidates(embed_query(it["question"]), True, main.MAX_SOURCES)
        if not cands or cands[0][1]["score"] < main.MIN_SCORE:
            ans = {"qwen": main.REFUSAL_ANSWER, "gpt4o": main.REFUSAL_ANSWER}
            src, sc = None, (round(cands[0][1]["score"], 3) if cands else None)
        else:
            sources, _ = main._route([c for c in cands if c[1]["score"] >= main.MIN_SCORE])
            msgs = [{"role": "system", "content": main.SYSTEM_PROMPT},
                    {"role": "user", "content": f"Question: {it['question']}\n\nSources:\n{pack_sources(sources)}"}]
            r = oa.post("/chat/completions", json={"model": "gpt-4o", "messages": msgs, "temperature": 0})
            r.raise_for_status()
            raw = {"qwen": generate(msgs), "gpt4o": r.json()["choices"][0]["message"]["content"] or ""}
            ans = {k: normalise_refusal_echo(strip_citation_markers(v))[0] for k, v in raw.items()}
            src, sc = sources[0][1].get("section_path"), round(sources[0][1]["score"], 3)
        rows.append({"id": it["id"], "class": it.get("class", it.get("kind")), "source": src, "score": sc,
                     "answers": ans, "mechanical": {k: score(it, v) for k, v in ans.items()}})
        print(it["id"], rows[-1]["mechanical"], flush=True)
    json.dump(rows, open(sys.argv[3], "w"), indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main_()
