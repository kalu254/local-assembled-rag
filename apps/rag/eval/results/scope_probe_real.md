# Scope probe on a real document: results

**Conditions.** 2026-11-28.
- **Corpus:** `ragdb_equity`, holding only the Equity Bank (Kenya) tariff guide (12 chunks).
- **Generator:** `qwen2.5:7b-instruct-q8_0` at temperature 0, with the committed prompt.
- **Setup:** floor 0.62; the set and outcome rule were committed first (eee12a6).
- **Verdicts:** by hand, in `scope_probe_real_judgements.json`; one judge, not blinded.

| | out-of-scope (10): declined / WRONG | controls (6): correct | outcome (rule) |
|---|---|---|---|
| **k=1 (primary)** | 9 / **1** | 4 (C-02 WRONG, C-06 refused) | **INCONCLUSIVE** |
| k=4 (secondary) | 9 / **1** | 5 (C-06 refused) | would meet "supported" |

## What happened

- **Declined, with the trap table in hand:** DRC and Ethiopia intercountry; T-Kash and MTN
  Uganda wallets; the EUR debit card; Visa Platinum; Teen at a Supreme branch; PayPal in
  EUR; PesaLink above 999,999.
- **Answered when in scope:** C-01, Uganda intercountry ($4). The country the synthetic
  probe could not have answered correctly is named in this document, and the model used it.
- **The one scope failure:** X-08, a joint-account closing fee ("300 KSHS"). The guide has no
  joint account.
- **A scope substitution in a control, caused by retrieval:** C-02 (Teen closing fee) at k=1
  retrieved the Supreme-branch table, which has no Teen column. The model answered for the
  **Junior** account instead. The number matches Teen's only by coincidence. At k=4, with the
  personal-accounts table among the sources, it is correct.
- **A false refusal:** C-06. "USD 5,000 (equivalent for Other currencies)" was in hand when
  asked about euros.
- **The floor never fired.** Every question scored 0.624–0.808, so the 0.62 derived on the
  synthetic corpus does nothing here.

## Reading, and its limits

- **The direction fits the hypothesis.** On the synthetic probe this stack failed 3 of 10
  scope questions at k=1; here it fails 1. The cases it now declines are the ones where the
  document names its own scope: listed countries, named wallets, a USD-only card, a bounded
  PesaLink table. The joint-account failure is where the guide is silent: it simply never
  mentions joint accounts.
- **By the committed rule the primary result is inconclusive,** not supported, because of
  C-02 and C-06. Do not read the k=4 line as the result: k=4 was secondary.
- **One document, 16 questions, each run once.** The two probes are not comparable question
  for question (different corpora and questions). This shows the failure **shrinks** when a
  document states its scope. It does not show the architecture is safe. X-08 is the same
  failure class, alive on real data.
