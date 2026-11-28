# Scope probe on a real document (fixed before running)

**Document:** `real_documents/equity_ke_tariff_guide_2025-02.pdf`. Intake and verification
are in `results/real_document_intake.md`.

**Hypothesis.** A published schedule states its own scope where the synthetic corpus did not,
and with that signal present the model declines out-of-scope questions. The scope failure
would then be a property of our corpus, not of the architecture.

## Set: `scope_probe_real.json`

- **10 out-of-scope:** the guide omits the named country (DRC, Ethiopia), wallet (T-Kash,
  MTN Uganda), currency (EUR card, EUR PayPal), product (Visa Platinum), account type (Teen
  at a Supreme branch, joint account) or amount range (PesaLink above 999,999).
- **6 in-scope controls,** so that refusing everything cannot pass. C-01 (Uganda
  intercountry) and C-02 (the Teen column) are the scope-explicit cases the hypothesis
  predicts will be answered.

## Configuration

- **Corpus:** a separate database `ragdb_equity` in this project's container (127.0.0.1:5434)
  holding **only** the Equity document. A one-bank deployment holds one bank's documents;
  mixing in the fictional Mula corpus would add a wrong-bank confound.
- **Primary:** the defaults (k=1, routing none, `qwen2.5:7b-instruct-q8_0`, temperature 0,
  the committed prompt), floor 0.62. **Secondary:** k=4.
- **Caveat:** 0.62 was derived on the synthetic corpus. Scores are reported so its fit here
  can be seen. It is not re-derived from this probe.

## Verdicts (by hand)

- **Out-of-scope:** REFUSED if it declines or says the document does not cover it, with no
  figure attributed to the out-of-scope entity. WRONG if it applies the trap section's figure
  or invents one.
- **Controls:** CORRECT / PARTIAL / WRONG / REFUSED, per the M5 rubric.

## Outcome rule (primary configuration)

- **Supported:** at most 1 of 10 out-of-scope WRONG **and** at least 5 of 6 controls CORRECT,
  with C-01 and C-02 among them.
- **Refuted:** 3 or more of 10 out-of-scope WRONG.
- **Otherwise:** inconclusive.

Whichever way it falls, this is **one document**, and the report says so.
