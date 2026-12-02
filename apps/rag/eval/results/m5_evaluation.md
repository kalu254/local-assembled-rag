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

---

# M5 experiments on `known_failures.json` (separate from the evaluation set)

**Design** (committed before running, d14aee1): one variable per variant against the
baseline, temperature 0, retrieval exactly as `/query`. K-01 is the primary case (KES 3,000
to M-Pesa → KES 15). K-02..K-07 are the six evaluation failures that had the gold chunk
retrieved; they are now contaminated for evaluation. Verdicts are by hand
(`m5_experiment_verdicts.json`). The mechanical check both missed a correct answer (K-06)
and passed a wrong one (K-04).

| item | M4 prompt, Q4 | **baseline**: current prompt, Q4 | 1a: + range instruction | 1b: 1a + answer if present | **2: Q8**, current prompt |
|---|---|---|---|---|---|
| K-01 3,000 → KES 15 | WRONG "free" | WRONG "Free" | CORRECT | CORRECT | CORRECT |
| K-02 800 → Free | CORRECT | refused | CORRECT | CORRECT | CORRECT |
| K-03 Airtel 45,000 → 55 | CORRECT | refused | refused | refused | refused |
| K-04 80,000 > cap | CORRECT | CORRECT | WRONG | WRONG | CORRECT |
| K-05 PesaLink on Plus → free | WRONG "KES 50" | refused | CORRECT | CORRECT | refused |
| K-06 QL fee on early repayment | CORRECT | refused | refused | CORRECT | refused |
| K-07 Finmate approve loans | CORRECT | refused | refused | refused | refused |
| **correct / wrong / refused** | 5 / 2 / 0 | 1 / 1 / 5 | 3 / 1 / 3 | 4 / 1 / 2 | **3 / 0 / 4** |

**Experiment 3 (14B) was not run.** By the agreed order it runs only if 1 and 2 both fail on
the primary case, and both fixed it.

**Reading.**
- **Two independent defects.**
  1. Range lookup is a capacity or quantisation problem. Q8 fixes K-01 with no new error;
     the range instruction also fixes it but makes a new WRONG on K-04.
  2. The false refusals come from the prompt. The current prompt refuses 5/7 at Q4 and 4/7
     at Q8; the M4 prompt refused none.
- **Untested, and the next experiment I would propose:** Q8 with the M4 prompt (wording
  leak aside) or with a refusal instruction that is less trigger-happy. It was not in the
  committed design, so it was not run.
- **Evidence is thin:** 7 items, each run once (deterministic at temperature 0). It points
  the way; it is not a measurement of the rates.
- **Latency is not measured here.** Q8 evicted Q4 from memory during the run.

---

# 2×2 on `known_failures.json`, and the one further evaluation run

**Change first.** The "You don't know." leak is now fixed after the model
(`normalise_refusal_echo`: exact whole-answer match, logged when it fires), not in the prompt.
Design and winner rule were committed before running (f5f3f5c). The rule: K-01 correct, then
fewest WRONG, then most CORRECT, then ties go to Q4, then to the M4 prompt.

| known_failures (7) | Q4 | Q8 |
|---|---|---|
| M4 prompt + normalisation | 5 / 2 / 0, K-01 WRONG | 5 / 2 / 0, K-01 WRONG |
| current prompt | 1 / 1 / 5, K-01 WRONG | **3 / 0 / 4, K-01 CORRECT** |

(correct / wrong / refused). The three cells run before reproduced exactly. Normalisation
never fired.

- **Independence is falsified.** With the M4 prompt, Q8 still answers K-01 "free", exactly as
  Q4 does. Q8 fixes the range lookup only together with the current prompt. The two defects
  interact, so no cell has correct range lookups without the refusal tax.
- **Winner by the rule: current prompt + Q8.** It is the only cell with K-01 correct.

**Evaluation set, second and final pass** (current prompt + `qwen2.5:7b-instruct-q8_0`,
temperature 0, floor 0.62 applied offline to a floor-0 run; `m5b_q8_*`). **The evaluation set
has now been seen twice. A third run would be meaningless.**

| answerable (27) | CORRECT | PARTIAL | WRONG | REFUSED (of which gold in hand) |
|---|---|---|---|---|
| Q4, first pass | 13 | 2 | 1 (E-A04) | 11 (8) |
| **Q8, second pass** | **15** | 1 | 1 (E-A14) | 10 (7) |

Should-refuse: 7/7 in both passes. What changed:
- E-A02 refused → CORRECT.
- E-A04 WRONG → CORRECT.
- E-A14 honest PARTIAL → **WRONG**: Q8 invents "you do not need to top up any specific amount"
  where the other section says at least KES 500. The two-section question, answered with
  confidence from the wrong half.

**Finding for the user, not another round.** The best cell still refuses 7 answerable
questions with the right section in hand (three fee-table lookups among them), and it traded
one wrong answer for another. Model refusals that ship a source: 14 above the floor.
Memory and latency for Q8 are not measured. `ANSWER_MODEL` still defaults to the Q4 build.
