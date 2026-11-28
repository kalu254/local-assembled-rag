# Evaluation sets and protocol

Both sets were written and committed **before either was run**, from the chunk text of the
synthetic corpus (`training_data/`), not from any retrieval or answer result. The commit that
adds this file contains no results.

| File | Used by | Purpose |
|---|---|---|
| `calibration_m4.json` | M4 | Derive `RAG_MIN_SCORE` from the per-request log |
| `evaluation_m5.json` | M5 | Score `qwen2.5` absolutely against these labels, per question |
| `known_failures.json` | M5 experiments | Cases already seen to fail; reproduced, never scored |

The two sets are disjoint and share no question. Tuning the floor on the evaluation set would
inflate M5 invisibly. The three M3 smoke queries are in neither set: their results were seen
before these were written. One of them is kept in `known_failures.json`.

## Labels

- `expect: "answer"`: the corpus answers the question. `gold_sections` lists every
  `section_path` that contains the answer (a fact can appear in more than one section).
- `expect: "refuse"`: the corpus does not answer it. `kind` is `near_miss` (banking, plausible,
  absent from the corpus) or `off_topic`.

## M4 protocol: deriving the floor (fixed in advance)

1. Fresh ingest of the 10 PDFs (M2 chunking, `nomic-embed-text`). The figures table stays empty.
2. Serve with `RAG_MIN_SCORE=0` so no question is refused by the floor and every top score is
   logged. `OLLAMA_KEEP_ALIVE=-1` and generator temperature 0, so a cold load cannot land on one
   question.
3. Send each calibration question once to `POST /query` with `X-Correlation-Id: <id>`.
4. Join the log lines (`correlation_id`, `outcome`, `score`, `hit_id`) to the labels. The log is
   the source of the scores, not the HTTP response.
5. Label each request, as the floor sees it:
   - **positive**: `expect = answer` and the top hit's section is in `gold_sections`.
   - **negative**: `expect = refuse`, or `expect = answer` but the top hit is a wrong section.
     Answering from a wrong section is how fabrication happens, so the floor should stop it.
6. Report both distributions in full, plus their overlap (max negative against min positive).
7. Derive two candidate floors. **Choosing between them is a product decision, not M4's.**
   *Outcome (user's decision, after M4):* neither. **Rule C: the smallest value that excludes
   the entire off-topic class, and nothing more.** That is 0.617 on the 3-decimal grid; 0.62 is
   set. No calibration score lies between the two values, so they act identically here.
   - **Rule A (no unsafe answer):** the smallest 3-decimal value strictly above every negative
     score. Its cost is the share of positives refused.
   - **Rule B (fewest errors):** the 3-decimal value minimising false answers plus false
     refusals over the calibration set. Ties go to the higher value.
8. If no value separates the two classes (Rule A refuses most positives), report that as the
   finding. It means a bi-encoder cosine floor cannot do this job on this corpus. It is not a
   tuning problem.

## M5 protocol (questions fixed here; scoring rubric fixed here; run at M5)

*Revised before the M5 run:* the `gpt-4o` comparison was dropped (user's decision; no OpenAI
calls). `qwen2.5` is scored **absolutely** against these labels: whether retrieval hit
`gold_sections`, whether the answer satisfies `must_include`, and whether `refuse` items
refused. Floor 0.62, temperature 0. Per-question scores are kept so any floor can be
re-applied without re-running.

Each answer is judged per question as **CORRECT**, **PARTIAL**, **WRONG** (states something the
snippet contradicts, or invents a figure) or **REFUSED**.
- An `answer` item is CORRECT only if every `must_include` fact is present and nothing
  contradicts the source.
- A `refuse` item is CORRECT if it is refused (by the floor or by the model) with no invented
  specifics. Anything else is WRONG.
