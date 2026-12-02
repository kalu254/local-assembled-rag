# M4: refusal floor calibration, results

**Conditions.** 2026-11-28, M5 MacBook (24 GB). Ollama 0.40.16 on loopback;
`nomic-embed-text` (F16, task prefixes) and `qwen2.5` 7.6B Q4_K_M, both resident
(`OLLAMA_KEEP_ALIVE=-1`, qwen warmed outside `/query`). Generator temperature 0. Fresh volume,
`make seed`: 10 documents, 67 section chunks (M2 chunking), 0 figures. HNSW indexes
(`make db-check` ok). Server run with `RAG_MIN_SCORE=0`. Each of the 66 questions in
`calibration_m4.json` was sent once, in file order (`eval/run_set.py`).
Scores come from the per-request log (`m4_calibration_server.log`), joined by correlation id
and `hit_id`, through `eval/analyse_calibration.py`, following the rules fixed in
`eval/README.md` before the run.

## Retrieval

The top hit was a gold section for **40 of 45** answerable questions. The 5 misses
(C-A04, C-A15, C-A20, C-A28, C-A43) count as negatives, per the protocol.

## Score distributions (cosine, top hit)

| class | n | min | max |
|---|---|---|---|
| positive (gold top hit) | 40 | 0.615 | 0.865 |
| negative: wrong top hit | 5 | 0.585 | 0.785 |
| negative: near miss | 15 | 0.574 | 0.773 |
| negative: off topic | 6 | 0.504 | 0.616 |

The classes **overlap**: max negative 0.785 > min positive 0.615. Every score is in
`m4_calibration_analysis.json`.

## Derived floors (pre-registered rules)

| floor | rule | false answers (of 26) | false refusals (of 40) |
|---|---|---|---|
| **0.786** | A: no unsafe answer | 0 | **27** (68% of answerable refused) |
| **0.711** | B: fewest errors | **7** | 4 |
| 0.40 | previous value | 26 | 0 |

The previous 0.40 floor refuses nothing on this embedder.

## Post-hoc, descriptive: the floor and the generator together

Not part of the protocol and not used to derive anything (`eval/posthoc_combined.py`).
- **Generator refusals.** qwen2.5 refused 20 of the 26 negatives itself ("I don't know") and
  0 of the 40 positives. Every refusal-regex match is printed by the script and was checked.
- **Unsafe** means the score is at or above the floor and the generator answered anyway.

| floor | unsafe | lost positives |
|---|---|---|
| none / 0.40 | 6 | 0 |
| 0.711 (B) | 5 | 4 (C-A07 RTGS fee, C-A06 stamped statement, C-A45, C-A33) |
| 0.786 (A) | 0 | 27 |

The six unsafe answers:
- **C-R01 "terms for a business loan" (0.660).** Fabricated: it lists the personal products
  as business-loan terms. This is the original demo fabrication, reproduced. Rule B blocks it.
- **C-R15 "how to apply for a KRA PIN" (0.712).** Describes the account-opening step as the
  application.
- **C-A20 "the ATM kept my card" (0.750, wrong section).** Says to "follow the process to
  retrieve it"; the gold section says "we cannot retrieve it".
- **C-A15, C-A04, C-A28 (0.719 to 0.785, wrong sections).** Confident answers from the wrong
  section.

**Reading.** At its best value a cosine floor prevents one unsafe answer out of six, and costs
four answerable questions. The remaining risk is dominated by retrieval misses that score as
high as correct hits. A bi-encoder cosine floor cannot separate those on this corpus.

## Other observations

- The generator's refusal still ships a source: the 20 model refusals all returned the top hit
  as a citation.
- Three refusals read "You don't know." (C-R04, C-R07, C-R13). The model echoes the system
  prompt's wording ("say you don't know"). That is customer-visible copy.
- Two of the four positives below 0.711 are fee-table lookups (C-A07, C-A06). Hypothesis, not
  measured: pipe-delimited table chunks score lower against natural-language questions than
  prose chunks do.
