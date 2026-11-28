"""M5 experiments on known_failures.json: prompt, then quantisation, then size. One variable
per variant against the baseline. Retrieval runs exactly as /query does (embed_query, best hit
across text and figures, pack_snippet); only the system prompt or the model changes.
Temperature 0. Never run against the evaluation set.

Pass criterion fixed here: an item passes if every must_include fact is in the answer and the
answer is not a refusal. K-01 is the primary case; K-02..K-07 are secondary readouts.

Usage: python eval/experiments.py <variant> [<variant> ...] --out results.json
"""
import json
import re
import sys
import time

import httpx

from rag import main
from rag.context import normalise_refusal_echo, pack_snippet, strip_citation_markers
from rag.embeddings import OLLAMA_URL, embed_query

PROMPT_BASELINE_M4 = (
    "You are a precise assistant. Answer using ONLY the provided snippet. "
    "Do not include citations, document ids or page references in your answer; "
    "sources are shown to the user separately. "
    "If the snippet does not answer the question, say you don't know."
)
# Pinned: the single-snippet prompt of commit 1c919f3, as the M5 experiments ran it.
# main.SYSTEM_PROMPT has since become the multi-source prompt.
PROMPT_CURRENT = (
    "You are a precise assistant. Answer using ONLY the provided snippet. "
    "Do not include citations, document ids or page references in your answer; "
    "sources are shown to the user separately. "
    'If the snippet does not answer the question, reply with exactly: "I don\'t know."'
)
# Experiment 1a: the targeted instruction only.
PROMPT_RANGE = PROMPT_CURRENT.replace(
    'If the snippet does not answer',
    "If the snippet contains a table, find the row that matches the question. When rows give "
    "ranges of amounts, choose the row whose range contains the amount in the question, and "
    "answer from that row. If the snippet does not answer",
)
# Experiment 1b: 1a plus an instruction against refusing when the answer is present.
PROMPT_RANGE_ANSWER = PROMPT_RANGE.replace(
    'If the snippet does not answer',
    "If the snippet contains the answer, give it even when it is worded differently from the "
    "question. Only if the snippet does not answer",
)

VARIANTS = {
    "baseline_m4_prompt": ("qwen2.5", PROMPT_BASELINE_M4),
    "baseline": ("qwen2.5", PROMPT_CURRENT),
    "exp1a_prompt_range": ("qwen2.5", PROMPT_RANGE),
    "exp1b_prompt_range_answer": ("qwen2.5", PROMPT_RANGE_ANSWER),
    "exp2_q8": ("qwen2.5:7b-instruct-q8_0", PROMPT_CURRENT),
    "exp3_14b": ("qwen2.5:14b", PROMPT_CURRENT),
    # 2x2 (designed after the M5 experiments; committed before running). Every cell applies
    # the post-model echo normalisation, as /query now does.
    "cell_m4prompt_q4": ("qwen2.5", PROMPT_BASELINE_M4),
    "cell_m4prompt_q8": ("qwen2.5:7b-instruct-q8_0", PROMPT_BASELINE_M4),
    "cell_current_q4": ("qwen2.5", PROMPT_CURRENT),
    "cell_current_q8": ("qwen2.5:7b-instruct-q8_0", PROMPT_CURRENT),
}
# WINNER RULE for the 2x2, fixed before running, applied to the hand verdicts:
#   1. K-01 must be CORRECT; 2. fewest WRONG; 3. most CORRECT; 4. ties go to Q4 (smaller,
#   already configured), then to the M4 prompt (fewer refusals measured on calibration).
# The winner gets exactly one more evaluation-set run. No further rounds.
REFUSAL = re.compile(r"\b(i|you) (do not|don't) know\b|does not contain", re.I)
_client = httpx.Client(base_url=OLLAMA_URL, timeout=600.0)


def norm(s):
    return " ".join(s.lower().split())


def run(variant, items):
    model, prompt = VARIANTS[variant]
    out = []
    for it in items:
        best = main._best_hit(embed_query(it["question"]), want_figures=True)
        kind, hit = best
        messages = [{"role": "system", "content": prompt},
                    {"role": "user", "content": f"Question: {it['question']}\n\nSnippet:\n{pack_snippet(hit, kind)}"}]
        t0 = time.perf_counter()
        r = _client.post("/api/chat", json={"model": model, "messages": messages, "stream": False,
                                            "keep_alive": -1, "options": {"temperature": 0}})
        r.raise_for_status()
        answer, normalised = normalise_refusal_echo(
            strip_citation_markers(r.json()["message"]["content"] or ""))
        refused = bool(REFUSAL.search(answer))
        hits = {m: norm(m) in norm(answer) for m in it["must_include"]}
        out.append({"id": it["id"], "variant": variant, "model": model,
                    "top_section": hit.get("section_path"), "score": round(hit["score"], 3),
                    "seconds": round(time.perf_counter() - t0, 2), "answer": answer,
                    "refused": refused, "echo_normalised": normalised, "must_include_hits": hits,
                    "passed": all(hits.values()) and not refused})
        print(f"{variant:26} {it['id']} pass={out[-1]['passed']!s:5} {answer[:110]!r}", flush=True)
    return out


def main_():
    args = sys.argv[1:]
    out_path = args[args.index("--out") + 1]
    variants = [a for a in args if a in VARIANTS]
    items = json.load(open("eval/known_failures.json"))["items"]
    results = []
    for v in variants:
        results += run(v, items)
    prev = json.load(open(out_path)) if __import__("os").path.exists(out_path) else []
    json.dump(prev + results, open(out_path, "w"), indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main_()
