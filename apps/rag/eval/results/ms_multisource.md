# Multi-source retrieval: results

**Conditions.** 2026-11-28, M5 MacBook (24 GB). Ollama 0.40.16 on loopback.
- **Models:** `qwen2.5:7b-instruct-q8_0` at temperature 0; `nomic-embed-text`; both resident.
- **Data:** the M4 ingest (10 docs, 67 chunks, 0 figures).
- **Serving:** floor 0.62 applied **live**. Multi-source prompt and fenced packing at every k
  (4100d47), so k is the only variable.
- **Protocol and held-out set:** committed first (eab4aaf). Hand verdicts are in
  `ms_judgements.json`; one judge, not blinded.

**k = 4**, by the committed rule on the calibration set (`choose_k.py`): recall of a gold
section was 40 / 42 / 43 / 44 / 44 of 45 at k = 1..5. At k = 4 the mean number of sources
clearing 0.62 is 3.49, so the per-source filter seldom trims (it did on H-M14).

## Held-out set (32 questions, run once at each k)

| | CORRECT | PARTIAL | WRONG | REFUSED |
|---|---|---|---|---|
| multi-section (13), k=1 | 1 | 6 | **3** | 3 |
| multi-section (13), k=4 | **10** | 3 | 0 | 0 |
| all answerable (23), k=1 | 9 | 6 | **3** | 5 |
| all answerable (23), k=4 | **18** | 3 | **1** | 1 |
| should refuse (9) | 9/9 at k=1 | | | 9/9 at k=4 |

**Two gates, two outcomes. Keep them apart.**
- **The coordinator's gate PASSES.** It requires that the should-refuse number holds (no
  fabrication on an out-of-corpus question): 9/9 here, 7/7 on the old set.
- **The stricter gate written into `MULTISOURCE.md` FAILS.** It requires no answer WRONG at
  k=4 that was not WRONG at k=1, and there is one: **H-S09**. Asked whether a KES 200,000
  Quick Loan is possible, with the right source present, it answers "**Yes**, … it is within
  the maximum … up to KES 150,000". At k=1 it lacked that source and refused.

**The k=1 baseline is not safe either.** Its 3 WRONG are all multi-section questions where it
invented the missing half:
- H-M03: Tier 1 limit given as "KES 50,000"; it is 70,000.
- H-M06: case number "starts with a number"; it starts with CMP-.
- H-M11: a generic online-banking procedure.

k=4 fixed all three.

## Old evaluation set at k=4: CONTAMINATED, regression check only

It is not a fair aggregate. It was written with five interval-lookup questions, so it
over-samples the failing class by construction. Read it as a probe, never as a verdict.

Compared per question with the M5 Q8 pass (k=1). Answerable went from 15 C / 1 P / 1 W / 10 R
to **17 C / 1 P / 3 W / 6 R**. Should-refuse 7/7.
- **Stopped working: three fee lookups on the Transfers table**, each now WRONG with other
  sources beside the table:
  - E-A01: KES 7,500 → "free" (KES 33).
  - E-A04: "Yes, you can send 80,000 in one go".
  - E-A05: "KES 50 if you are on Mula Plus" (free on Mula Plus).
- **Started working:** E-A09, E-A12, E-A14 (top-up now "at least KES 500"), E-A27.

## Reading

- Multi-source does what it was for: on multi-section questions CORRECT rises from 1 to 10 of
  13, and invented missing halves go from 3 to 0. Refusals held: 9/9 and 7/7.
- **It re-breaks one known defect.** The four new WRONG answers across both sets (H-S09,
  E-A01, E-A04, E-A05) are all a **numeric comparison against a stated bound**: the K-01
  defect that Q8 fixed at k=1. Multi-source did not add a failure mode. It changed the context
  around a capability already known to be fragile.
- **Sources on refusal:** at k=4, model refusals above the floor still ship every shown source.
  Held-out k=4: H-R01, R03, R04, R05, R07, R08 and H-S08, each with up to 4 sources.

## Latency (`run_set.py`, per request, warm)

| | median | p90 | max |
|---|---|---|---|
| held-out k=1 | 1.37 s | 2.64 s | 3.65 s |
| held-out k=4 | **2.35 s** (+72%) | 3.92 s | 6.62 s |
| old set k=4 | 1.78 s | 3.39 s | 6.19 s |

## Caveats a reader must see

- **The default is less tested than it looks.** `RAG_MAX_SOURCES=1` now runs under the
  multi-source prompt and fenced packing, which differ from M5. Its only measurement is the
  held-out k=1 run above, which had **3 WRONG** on multi-section questions.
- **Server logs on older branches.** `*.log` is gitignored, so the per-request logs that the
  M4 and M5 scores come from were first committed on this branch (80a9257).
  `m4-recalibrate-floor` and `m5-answer-quality` cite them but do not contain them.

## Not done

- The production contract, `experience-service` and the app are untouched.
- `RAG_MAX_SOURCES` defaults to 1. But the prompt and packing now differ from M5 at k=1, and
  the held-out k=1 run is the only measurement of that default.
