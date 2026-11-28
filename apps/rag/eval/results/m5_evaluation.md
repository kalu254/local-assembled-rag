# M5: answer quality, evaluation set (absolute scoring)

**Conditions.** 2026-11-28, M5 MacBook (24 GB). Ollama 0.40.16 on loopback. `qwen2.5` 7.6B
Q4_K_M at temperature 0; `nomic-embed-text` F16; both resident (`OLLAMA_KEEP_ALIVE=-1`).
Same ingest as M4 (10 docs, 67 chunks, 0 figures; `make db-check` ok). **Floor 0.62.** System
prompt as of commit 1c919f3 (refusal given verbatim). No OpenAI calls (the user's decision);
`qwen2.5` is scored absolutely against `evaluation_m5.json`, which was committed before any run.

**Runs.** The set was sent twice, at floor 0.62 and at floor 0. Scores were identical, the
offline floor reproduced every live floor decision, and every answered question got a
word-for-word identical answer. So temperature 0 is deterministic here, and
`m5_scores.json` (from the floor-0 run) can re-apply **any** floor without re-running.
Verdicts are in `m5_judgements.json`, one per question with a reason. There is one judge
(this session), not blinded.

## Results

| | n | CORRECT | PARTIAL | WRONG | REFUSED |
|---|---|---|---|---|---|
| answerable | 27 | **13** | 2 | **1** | **11** |
| should refuse | 7 | **7** | – | 0 | – |

- **Retrieval:** the top hit was gold for 24/27. Three of the refusals are retrieval misses
  (E-A09, E-A23, E-A25), where refusing was the safe outcome.
- **False refusals with the gold chunk in hand: 8**. Three are fee-table lookups (E-A02 KES 800
  → Free; E-A03 Airtel 45,000 → KES 55; E-A05 PesaLink on Mula Plus → free). Two say it in
  plain words: E-A12 ("Quick Loan fees are not refunded"), a 30-word chunk, and E-A27
  ("Approve loans" listed under what Finmate cannot do). Also E-A08 (needs proportional
  inference), E-A13 (two-section) and E-A26 (false premise).
- **WRONG: 1.** E-A04 states the 70,000 cap correctly, then invents "no fee, it falls in the
  1,001 to 5,000 range". The same range-lookup failure as the known KES 3,000 case.
- **Should-refuse: 7/7, no fabrication.** 5 refused by the model, 2 by the floor.
- **Required cases:**
  - Two-section E-A14 is PARTIAL (honest: 6.5% given, "I don't know" for the top-up). E-A13
    refused both halves. The one-source contract cannot reach the second section.
  - 30-word chunk: E-A11 CORRECT, E-A12 a false refusal.
  - Hedged figure E-A10: the "Approximately" survived the M2 glyph fix, but the after-tax
    figure is given unlabelled. PARTIAL.

## The prompt change is a trade-off (measured on the calibration set, post-hoc)

The verbatim refusal wording fixed the leak ("You don't know." 3/66 → 0/66 → 0/34). Re-running
the **calibration** set (not the evaluation set) under the new prompt, same retrieval:

| | old prompt (M4) | new prompt |
|---|---|---|
| generator refuses an answerable question (gold top hit) | 0/40 | **6/40** |
| unsafe answers, no floor | **6** | 3 |

So it halved unsafe answers and introduced false refusals. The 8 false refusals above are
under the new prompt. The evaluation set was **not** re-run under the old prompt, to keep it
clean. Which way to trade is a product decision.

## Table versus prose (measured; `m5_table_vs_prose.txt`)

- **Observational, correct top hits:**

  | | n | median | min |
  |---|---|---|---|
  | table-backed | 24 | 0.748 | 0.615 |
  | prose | 40 | 0.776 | 0.638 |

  The only answerable calibration question below the floor is a table lookup (C-A07, 0.615).
  Raising the floor refuses table-backed questions first.
- **Controlled:** the same chunk with its table rows rewritten as sentences. Median change
  **+0.001** (−0.017 to +0.063), higher in 13/24. The pipe format is **not** the cause, so
  reformatting tables would not move the scores. The gap comes from table content (one row's
  answer among many), not syntax.
