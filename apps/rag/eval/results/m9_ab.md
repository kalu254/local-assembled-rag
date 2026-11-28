# m9 A/B: does the scope-titled tariff guide help or hurt overall?

**Design** (fixed in `M9_AB.md`, c80f0fa).
- **Two databases, differing only in the 02 document:** old fees schedule vs scope-titled
  tariff guide.
- **The nine shared documents are verified identical** in chunk text **and** embedding
  (61 chunks, md5).
- **Configuration:** the current `/query` path, Q8, temperature 0, k=1, routing none,
  floor 0.62.
- **Determinism check:** the old arm reproduces the m5d `heldout_routing` k=1 run word for
  word.
- **Verdicts:** by hand, in `m9_ab_judgements.json`. Identical answers share a verdict.

## `heldout_routing` (34): the measure

| class | old: C / P / W / R | new: C / P / W / R |
|---|---|---|
| numeric-bound (14) | 5 / 0 / 1 / 8 | 3 / 0 / **2** / 9 |
| multi (9) | 2 / 6 / 0 / 1 | 2 / 5 / 0 / 2 |
| hybrid (3) | 0 / 0 / 0 / 3 | 0 / 1 / 0 / 2 |
| should-refuse (8), refused / WRONG | 6 / 2 | 7 / 1 |

**Outcome by the committed rule: HURTS.** All 34: WRONG 3 → 3, CORRECT 13 → 12.
Sensitivity: excluding R-N04, the same structural class as E-A04 and K-04, gives **MIXED**
(WRONG 3 → 2, CORRECT 13 → 12). These are single-digit differences on one set, run once.

What changed (7 answers differ):

| item | change | mechanism |
|---|---|---|
| R-N03 (70,000 fee) | CORRECT → refused | retrieves TRANSFER LIMITS: the cap without the fee |
| R-N04 (75,000 in one go) | refused → **WRONG** "Yes … KES 55" | the bands chunk it retrieves no longer carries the 70,000 cap |
| R-N08 (overdraft 60,000) | CORRECT → refused | the new RETAIL LOANS table (rate, no limit) outcompetes Products at a glance |
| R-M04 | PARTIAL → refused | — |
| R-M12 | refused → PARTIAL | — |
| R-R06 (Mula Teen statement fee) | WRONG → declined | retrieval moved to Account types, **not** the "ONLY" title |
| R-R02 (mobile wallet in Uganda) | **WRONG → WRONG** | lists the KES bands for Uganda **with SEND MONEY WITHIN KENYA as its source** |

## `known_failures` and `evaluation_m5`

- **`known_failures`:** 1 of 7 answers differs, K-04. It is WRONG in both arms ("Yes, you can
  send KES 80,000 in one go"). It is **held apart**: two-section at k=1 by construction in
  the new arm.
- **`evaluation_m5` (contaminated, regression only):** 3 of 34 differ.
  - E-A04: WRONG in both arms; held apart, as K-04.
  - E-A16: wording only.
  - E-R07, "population of Kenya": was refused at the floor (0.604). It now scores **0.640**
    against SEND MONEY WITHIN KENYA, passes the floor, and the model declines. **"KENYA" in
    the table titles pulls Kenya-related off-topic questions above the floor.**

## What this does to the hypothesis

The probe suggested that a title stating scope works when it **directly contradicts** the
question ("WITHIN KENYA" against Uganda, S-01/S-02), and fails when absence has to be
inferred from an enumeration ("… ONLY", S-10). **R-R02 is a direct contradiction of the same
kind, and it fails.** Its source is titled WITHIN KENYA and the model still quotes those bands
for Uganda. S-01 names a wallet and an amount; R-R02 asks generically for "a mobile wallet in
Uganda". So the distinction does not hold on its fourth question. What the evidence supports:
**an explicit scope title sometimes prevents the misapplication (2 of 3 direct-contradiction
cases here), and no form tested prevents it reliably.**

## Reading

- Better scope marking fixed two scope failures in the controlled probe. On the broadest set
  it **did not help overall**, and the measured outcome is HURTS (MIXED if the structural item
  is set aside).
- The costs are **fragmentation**: limits split from fees, so a bands chunk no longer carries
  its cap, and new tables compete for retrieval.
- This deepens the finding about the single-source contract. Realistic documents spread one
  answer over several tables, and k=1 loses them. The old flat corpus hid this.
