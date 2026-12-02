# Table-aware routing: results

**Conditions.** 2026-11-28, M5 MacBook (24 GB). Ollama 0.40.16 on loopback.
- **Models:** `qwen2.5:7b-instruct-q8_0` at temperature 0; `nomic-embed-text`; both resident.
- **Data:** fresh re-ingest with `meta.has_table`. All 67 chunk texts **and embeddings** are
  byte-identical to the previous ingest, so retrieval is unchanged; 14 chunks have a table.
- **Serving:** floor 0.62 live; multi-source prompt and fenced packing for every config.
- **Protocol and set:** committed first (f0624f9). Hand verdicts are in `rt_judgements.json`;
  one judge, not blinded.

| `heldout_routing` (34) | numeric (14) C/P/W/R | multi (9) | hybrid (3) | should-refuse refused (8) | WRONG total | CORRECT (of 26) | median / p90 |
|---|---|---|---|---|---|---|---|
| k1 | 5/0/1/8 | 2/6/0/1 | 0/0/0/3 | **6** | 3 | 7 | 0.90 / 3.53 s |
| k4 | 7/0/3/4 | 5/2/2/0 | 2/0/1/0 | **7** | 7 | 14 | 3.27 / 5.40 s |
| route_best (routed 16/33) | 6/0/1/7 | 4/3/2/0 | 1/0/0/2 | **6** | 5 | 11 | 1.73 / 4.40 s |
| route_any (routed 27/33) | 6/0/1/7 | 2/5/1/1 | 1/0/0/2 | **6** | 4 | 9 | 1.22 / 4.03 s |

## Gates and winner (as committed)

- **Gate 1 (every should-refuse refused) FAILS in every configuration, k1 included.** There
  are two fabrications:
  - **R-R02**, "send to a mobile wallet in Uganda": every config lists the *domestic*
    mobile-wallet fee bands as Uganda's fees.
  - **R-R06**, "stamped statement fee for a Mula Teen account": k1, route_best and route_any
    say "KES 200 per month covered", applying the Everyday column to an account the table
    does not cover. Only k4 refused.
- **Gate 2** (no new WRONG under routing that is WRONG under neither k1 nor k4) passes for
  both routed configs.
- **No winner**, so the contaminated regression runs (`heldout_multisource`, `evaluation_m5`)
  were **not run**, per the protocol.

## Reading

- **The safety side has now failed, and not because of multi-source.** The earlier 9/9 and
  7/7 came from should-refuse questions that were not tempting enough. These eight were
  written as numeric near-misses next to a real table (another country, an account the table
  omits). The model applies the nearest table, at one source as readily as at four. The
  failure is in reading a table's scope, and the cosine floor cannot see it (R-R02 and R-R06
  score like real hits).
- **Routing does what it targets.** Table-backed numeric WRONG falls from 3 (k4) to 1
  (route_best and route_any both remove R-N02 and R-N04). It does not fix R-N09, a
  prose-backed bound ("set the limit to KES 500 … between KES 1,000 and 300,000") that every
  config gets wrong.
- **Routing pays in refusals and multi-section answers.**
  - Numeric refusals: 4 (k4) → 7.
  - Multi correct: 5 → 4 (route_best) or 2 (route_any).
  - Hybrid correct: 2 → 1.
  - route_any routes 27 of 33 and behaves almost like k1; route_best keeps more of k4's gains.
- **k4 answers most and is wrong most:** 14 CORRECT and 7 WRONG, among them an inverted
  liability rule (R-M03) and "Yes, you can send KES 350,000" against a 300,000 limit (R-M10).
  **k1 is wrong least and answers least:** 3 WRONG, 7 CORRECT, 8 of 14 numeric questions
  refused.
- **The refusal tax persists.** Several numeric questions are refused in every config with the
  right section in hand: R-N07, R-N10, R-N14.

None of the four configurations is safe on this set. The choice between them is a choice of
which failure to accept. That is the user's decision, not a tuning result.
