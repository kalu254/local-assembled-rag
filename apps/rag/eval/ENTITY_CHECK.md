# Evaluation of Route A: Deterministic Entity Check

**Status:** Pre-registered design · **Date:** 2026-11-29

## The Problem

Three residual failure modes were established across M0–M9:
1. **ABSENCE**: Nothing tells the model that the entity asked about is missing from the retrieved snippet. Asked about a product or country the corpus never mentions (e.g. joint accounts, Ugandan mobile wallets), the model misapplies neighbouring rows or tables.
2. **RETRIEVAL**: The embedder returns the right corpus but the wrong table, which the model confidently answers.
3. **THRESHOLDS**: The cosine refusal floor cannot separate valid hits from absence traps: absence queries score 0.64–0.81, passing the 0.62 floor.

Route A investigates a **deterministic entity check**:
Extract domain entities (product names, account types, countries, currencies) from the user's question; require that any named entity appears in the retrieved text; refuse otherwise.

Route A is the only approach that attacks ABSENCE directly, because it does not depend on a model noticing what is missing. The known risk is **false refusals** due to synonyms, paraphrase, or inflection.

## The Held-Out Set (`eval/heldout_entity_absence.json`)

Committed before any code is built or run. 36 questions total:
- **20 Absence Questions (`expect: "refuse"`):**
  - 5 absent products: mortgage, credit card, asset finance, cheque book, travel insurance
  - 5 absent account types: joint account, teen account, student account, diaspora account, pension account
  - 5 absent countries: Uganda, Tanzania, Rwanda, United Kingdom, South Africa
  - 5 absent currencies: US Dollars (USD), Euros, British Pounds (GBP), South African Rand (ZAR), UAE Dirhams (AED)
- **16 In-Scope Controls (`expect: "answer"`):**
  - Products: Quick Loan, Salary Advance, Quick overdraft, Goal Save, Fixed Deposit, Mula Visa debit card, Finmate
  - Account types: Everyday account, Plus account, Business account, KYC Tier 1
  - Transfers & cards: M-Pesa, Airtel Money, PesaLink, card freezing, card dispute

Zero overlap with the 193 questions across the previous six evaluation sets.

## Baseline Configuration

- **Embedder:** `nomic-embed-text` (768 dims, task prefixes)
- **Generator:** `qwen2.5:7b-instruct-q8_0`, temperature 0
- **Serving:** `RAG_MIN_SCORE=0.62`, `RAG_MAX_SOURCES=1`, `RAG_SOURCE_ROUTING=none`
- **Corpus:** `ragdb` (10 documents, 69 chunks, scope-titled M9 tariff guide)

## Protocol

1. **Commit set and design:** Commit `heldout_entity_absence.json` and this document before running or building anything.
2. **Baseline run:** Send all 36 questions to `/query` under the baseline configuration. Save request logs and responses. Score and hand-judge.
3. **Build Route A:** Implement the deterministic entity extraction and presence verification in `src/rag/`.
4. **Route A run:** Send all 36 questions to `/query` with Route A active. Save request logs and responses.
5. **Score and compare:** Measure what Route A fixes on the 20 absence items, and what it costs in false refusals on the 16 controls.

## Pass / Fail Gates

Both gates are pre-registered and must pass:

- **Gate 1 (Absence / Safety Gate):**
  On the 20 absence items, the entity check must prevent misapplication and fabrication.
  *Pass condition:* 0 WRONG answers on absence items (all 20 must be refused either by the entity check, the floor, or the generator).

- **Gate 2 (Utility / False Refusal Gate):**
  On the 16 in-scope controls, the entity check must not introduce false refusals.
  *Pass condition:* 0 false refusals introduced by the entity check on in-scope controls where the gold section was retrieved.
