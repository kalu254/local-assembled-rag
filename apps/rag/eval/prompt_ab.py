"""Prompt A/B at the default configuration (eval/SCOPE_PROMPT.md). Runs the real /query path
(candidates, floor gate, pack_sources, echo normalisation) with the system prompt swapped.

Usage: python eval/prompt_ab.py <variant> <set.json> <out.jsonl>
"""
import json
import sys
import time

from rag import main
from rag.context import normalise_refusal_echo, pack_sources, strip_citation_markers
from rag.embeddings import embed_query
from rag.generation import generate

SCOPE_SENTENCES = (
    "A fee, limit or rate applies only to the products, account types and places its source "
    "names. If the question asks about one the sources do not name, such as another country, "
    "an account type they do not list or a product they do not offer, do not apply the "
    "sources' figures to it; say that the sources do not cover it. When the sources do cover "
    "what is asked, answer from them in full. "
)
REFUSAL_LINE = 'If the sources do not answer the question, reply with exactly: "I don\'t know."'
assert main.SYSTEM_PROMPT.endswith(REFUSAL_LINE)
PROMPTS = {
    "baseline": main.SYSTEM_PROMPT,
    "scope": main.SYSTEM_PROMPT[: -len(REFUSAL_LINE)] + SCOPE_SENTENCES + REFUSAL_LINE,
}


def answer(question, prompt):
    candidates = main._candidates(embed_query(question), True, main.MAX_SOURCES)
    if not candidates or candidates[0][1]["score"] < main.MIN_SCORE:
        return main.REFUSAL_ANSWER, [], candidates[0][1]["score"] if candidates else None
    sources, _ = main._route([c for c in candidates if c[1]["score"] >= main.MIN_SCORE])
    messages = [{"role": "system", "content": prompt},
                {"role": "user", "content": f"Question: {question}\n\nSources:\n{pack_sources(sources)}"}]
    text, _ = normalise_refusal_echo(strip_citation_markers(generate(messages)))
    return text, [h.get("section_path") for _, h in sources], sources[0][1]["score"]


if __name__ == "__main__":
    variant, set_path, out_path = sys.argv[1:4]
    assert (main.MAX_SOURCES, main.SOURCE_ROUTING, main.MIN_SCORE) == (1, "none", 0.62), "defaults only"
    with open(out_path, "w") as out:
        for it in json.load(open(set_path))["items"]:
            t0 = time.perf_counter()
            text, shown, score = answer(it["question"], PROMPTS[variant])
            out.write(json.dumps({"id": it["id"], "variant": variant, "answer": text, "shown": shown,
                                  "best_score": round(score, 3) if score is not None else None,
                                  "seconds": round(time.perf_counter() - t0, 2)}, ensure_ascii=False) + "\n")
            print(f"{variant} {it['id']} {text[:120]!r}", flush=True)
