# Mula tariff guide (m9): what changed, and the impact on every eval set

**Nothing has been re-run.** The sets are not edited. The proposed gold changes are in
`eval/m9_gold_remap_proposal.json`, waiting for approval.

## The change

`02_mula_fees_and_charges.pdf` is replaced by `02_mula_tariff_guide.pdf`, built from source by
`corpus/build_tariff_guide.py` (byte-identical across builds). The original is kept at
`corpus/superseded/` as the reference; it is not ingested.

- **Same facts.**
  - All 58 table cells and 14 of 15 prose sentences of the old text are present verbatim.
    The 15th is the caption of an image that was never ingested.
  - No number in the new guide is new.
  - Tests assert all of this.
- **New form.** Seven tables, each titled with its own scope:
  - ACCOUNT MAINTENANCE … ONLY (KES)
  - SEND MONEY WITHIN KENYA (KES)
  - SEND MONEY OUTSIDE KENYA (SWIFT)
  - TRANSFER LIMITS AND QUOTES (TRANSFERS WITHIN KENYA)
  - MULA VISA DEBIT CARDS AND ATMs (KES)
  - RETAIL LOANS AND OVERDRAFTS (KES)
  - FEE REFUNDS (ALL FEES IN THIS GUIDE)

  The old "2. Transfers" is split three ways. A bottom-margin note says: "SYNTHETIC TEST
  CORPUS: Mula Bank is fictional and this is not a published tariff".
- **New scope claims.** No figure changed, but these are new statements. They are listed in
  `corpus/mula_tariff.py` `NEW_SCOPE_CLAIMS`:
  - "(KENYA)" and "RETAIL" in the title;
  - account maintenance applies to Everyday, Plus and Business **only**;
  - the bands, PesaLink and RTGS are **within Kenya**;
  - SWIFT is **outside Kenya**;
  - the 70,000 cap and the 120-second quote apply **within Kenya**;
  - the cards are **Mula Visa debit cards**;
  - the loans are **retail**;
  - refunds cover **all fees in this guide**;
  - all charges are **in KES**.
- **Working corpus (`ragdb`).**
  - Now 10 Mula documents, 69 chunks; the old schedule and the Equity guide are removed.
  - `ragdb_equity` and the committed Equity PDF remain, so m8 is reproducible.
  - The stored SEND MONEY WITHIN KENYA chunk was compared against a 300-dpi render of the
    page: all 7 rows match. Its md5 is unchanged after the footer fix.
- **One defect caught visually,** not by any text test: the note was drawn past the page edge
  (extraction recovered it; a reader saw "Effective 1"). It now wraps, and a test guards it.

## Impact on the eval sets

| set | items | untouched | gold or trap section to remap | dead |
|---|---|---|---|---|
| calibration_m4 | 66 | 59 | 7 | 0 |
| evaluation_m5 | 34 | 23 | 11 | 0 |
| heldout_multisource | 32 | 28 | 4 | 0 |
| heldout_routing | 34 | 26 | 8 | 0 |
| known_failures | 7 | 2 | 5 | 0 |
| scope_probe (traps) | 10 | 4 | 6 | 0 |
| **total** | **183** | **142** | **41** | **0** |

`scope_probe_real` (Equity) is unaffected.

- **Remap rules.**
  - Old sections 1, 3, 4 and 5 map one-to-one.
  - "2. Transfers" is decided per item:
    - fee bands, PesaLink and RTGS go to WITHIN KENYA;
    - the 70,000 cap goes to LIMITS (R-N04 only to LIMITS; E-A04 and K-04 to both);
    - S-03 (inbound from the UK) has its trap moved to OUTSIDE KENYA (SWIFT).
- **No item is dead.**
  - Two items were flagged at first because their `must_include` is not literal text:
    E-A08 "KES 1,200" (6% × 20,000) and E-A26 "no dormant account fee" (the row reads "None").
  - Neither was literal under the old corpus either, so the flag predates the change. Their
    supporting facts are preserved verbatim.
- **Should-refuse items stay should-refuse.** No new scope claim makes any of them
  answerable. Several are now marked explicitly in the document: Uganda and Tanzania against
  "WITHIN KENYA", Mula Teen against "… ONLY".

## What a re-run will change, and what it will not

- **Labels stay valid; results do not carry over.** Every earlier score was taken on the old
  corpus. The 02 chunks differ in text and number (6 → 8), so retrieval scores and
  competitors shift.
- **The floor must be re-derived** (Rule C) on the remapped calibration set.
- **The cap moved into its own table.** Questions that combine a transfer fee with the
  70,000 cap (E-A04, K-04) now need two sections. At k=1 they become two-section questions
  by construction.
