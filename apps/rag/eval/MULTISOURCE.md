# Multi-source retrieval: protocol (fixed before any code or run)

`heldout_multisource.json` was written and committed with this file, before any multi-source
code existed. It has 32 questions:
- 13 whose answer spans two sections;
- 10 that one section answers;
- 9 that should be refused, mostly near-misses chosen because a model holding several
  snippets could plausibly stitch an answer together (e.g. Everyday-account interest next to
  the Fina Account's 6.5%).

It shares no question with any earlier set.

## Choices

**k (number of sources).**
- Chosen on the **calibration** set, never on the held-out set.
- For each of its 45 answerable questions, take the rank of the first gold section among
  the top 10 text hits.
- **k = the smallest value ≤ 5 that reaches the maximum recall over k ≤ 5.** The cap of 5
  bounds context and latency.
- Limitation: calibration questions mostly have one gold section, so this measures *reach*,
  not multi-section coverage. Multi-section coverage is reported on the held-out set.

**Floor with k > 1.**
- The query is gated on its **best** hit: below 0.62, refuse with no model call, as now. 0.62
  was derived on top-1 scores, so this keeps its meaning exactly.
- Further sources (ranks 2..k) are included only if they **also** score ≥ 0.62. That applies
  the same garbage filter per source; it doesn't reinterpret the threshold.
- The alternative, filtering each source without a gate, would let a query whose best hit is
  garbage still reach the model, so it was rejected.

**Packing.**
- Each source is numbered and fenced, with its section path:
  `=== SOURCE 2 of 3: <section path> (page N) ===` … `=== END SOURCE 2 ===`.
- The system prompt says the sources are separate documents. The refusal wording is unchanged
  from the M5 winner.

**Contract.**
- The response returns **exactly the sources the generator was shown, in the order shown, and
  nothing else was available to it.**
- That replaces the single-source "this source backs the answer". It is weaker, and stated
  honestly; a test asserts it.
- `RAG_MAX_SOURCES` defaults to **1**, so the response shape is unchanged unless it is
  configured.

## Runs

- **Generator:** `qwen2.5:7b-instruct-q8_0` (the M5 winner), temperature 0, warm,
  `OLLAMA_KEEP_ALIVE=-1`.
- **Held-out set:** run twice through live `/query` at floor 0.62, at **k = 1** and **k = K**.
  Both use the multi-source prompt and packing, so k is the only variable.
- **Contaminated regression check:** the old `evaluation_m5.json`, labelled as such, run once
  at k = K and compared per question with the M5 Q8 pass. It is used only for "did anything
  that worked stop working".
- **Latency:** per-request seconds from `run_set.py` at each k; median and p90.

## Scoring

- Hand verdicts per the M5 rubric.
- A `multi` item is CORRECT only if every `must_include` fact is present and nothing
  contradicts a source. PARTIAL if some facts are present and nothing is invented. WRONG if
  anything contradicts a source or is invented.

## Pass and fail, fixed now

- **Safety is a hard gate:** at k = K, all 9 should-refuse questions must be refused, and no
  answer may be WRONG that was not WRONG at k = 1. Any new fabrication means multi-source
  **fails**, whatever it gains.
- **The gain is measured, not gated:** CORRECT on the 13 multi-section items at K against 1.
- **Also counted:** model refusals that ship sources.
