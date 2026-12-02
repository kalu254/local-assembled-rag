# Table-aware source routing: protocol (fixed before any code or run)

**Hypothesis.** The four new WRONG answers at k=4 are one defect: a numeric comparison against
a stated bound, misread when the bounding table sits among other sources. Giving a
table-backed query its table alone should restore k=1's numeric behaviour and keep k=4's
multi-section gains.

## Set

`heldout_routing.json`, committed with this file, before any code. 34 questions, disjoint from
every earlier set:
- **14 numeric-bound** comparisons (10 table-backed, 4 prose-backed; boundary values included);
- **12 multi-section**, 3 of them hybrids that also need a numeric comparison;
- **8 should-refuse**, tempting numeric near-misses plus 1 off-topic.

Every `must_include` fact appears verbatim in its gold text (checked).

**Contaminated, regression only:** `heldout_multisource.json` and `evaluation_m5.json`.

## Signal

At ingest each chunk stores `meta.has_table`: true if any block the chunker classified as a
table is in the chunk. It is computed in `chunking.py` and was discarded before. Retrieval
returns it; it never goes on the wire.

## Configurations

All use Q8, temperature 0, floor 0.62 live, the multi-source prompt and the fenced packing.
Candidates are the top 4 that clear the floor (gate on the best hit, as in MULTISOURCE.md).

| name | rule |
|---|---|
| `k1` | 1 source |
| `k4` | up to 4 sources |
| `route_best` | **1 source if the best hit has a table**, else up to 4 |
| `route_any` | **1 source if any of the up-to-4 candidates has a table**, else up to 4 |

How they should differ:
- `route_best` keeps k=4 when a table is a lower-ranked distractor, so it can still misread a
  table it was not routed around.
- `route_any` protects every table, but falls back to one source more often, including on
  multi-section questions, so it gives up multi-section gains.

Routing frequency is reported for both.

## Gates and winner (fixed now)

- **Gate 1 (the coordinator's):** every should-refuse question refused.
- **Gate 2 (strict):** no answer WRONG under the routed config that is WRONG under neither
  `k1` nor `k4`. A routed config must not invent a new failure.
- **Winner between `route_best` and `route_any`:** Gate 1 must pass. Then fewest WRONG, then
  most CORRECT. Ties go to `route_best` (fewer single-source fallbacks).
- **Only the winner** runs on the two contaminated sets, as a regression check.

## Scoring

Hand verdicts per the M5 rubric, as in MULTISOURCE.md. Results are reported separately for
the numeric, multi and hybrid classes, plus latency (median and p90) per config.
