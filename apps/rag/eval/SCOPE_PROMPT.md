# Scope instruction in the prompt: last tuning attempt (fixed before running)

**Hypothesis.** The model takes a figure from a table without checking that the table covers
the entity asked about. Telling it to check fixes that.

**Configuration.** Defaults only: `RAG_MAX_SOURCES=1`, routing none, `qwen2.5:7b-instruct-q8_0`,
temperature 0, floor 0.62. **The prompt is the only variable.** `eval/prompt_ab.py` runs the
real `/query` path (`main._candidates`, the floor gate, `pack_sources`, echo normalisation)
with the system prompt swapped.

## Prompts

- **baseline:** `main.SYSTEM_PROMPT` as committed. It already contains the verbatim refusal line.
- **scope:** baseline plus two sentences inserted before the refusal line:

  > A fee, limit or rate applies only to the products, account types and places its source
  > names. If the question asks about one the sources do not name, such as another country,
  > an account type they do not list or a product they do not offer, do not apply the
  > sources' figures to it; say that the sources do not cover it. When the sources do cover
  > what is asked, answer from them in full.

  By design it adds **no new canned refusal string**. M5 measured that a pre-formed escape
  made refusing cheaper than answering (false refusals 0/40 → 6/40). The last sentence
  argues for answering, to counter the push toward refusal.

## Sets

- `scope_probe.json` (10, all should decline).
- `heldout_routing.json`, all 34. Its 26 answerable items are the cost gate; its 8
  should-refuse are a secondary readout. **This set is contaminated**: it has been run and its
  failures are known. It is used only to compare two prompts on the same questions, never for
  an absolute claim.

## Gates (both must pass)

- **A, scope fixed.** Of the three scope-probe questions WRONG under baseline (S-01, S-02,
  S-10 at the last run), **at least 2** are no longer WRONG, and **none** of the other seven
  becomes WRONG.
  - Declining counts if it says the sources do not cover the entity. It may mention what they
    do cover, but only if it **does not attribute any figure to the out-of-scope entity**.
- **B, cost bounded.** On the 26 answerable items, CORRECT(scope) ≥ CORRECT(baseline) − 1 and
  WRONG(scope) ≤ WRONG(baseline). The baseline is a **fresh** run in the same session, not an
  earlier result.

Verdicts by hand, per the M5 rubric. **If either gate fails, this is the end of prompt and
configuration tuning** (the coordinator's instruction), and the report says so plainly.
