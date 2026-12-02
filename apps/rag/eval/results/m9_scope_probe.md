# m9 scope probe: the controlled comparison

**Design** (fixed in `M9_RERUN.md`, 6bb36bf, before running). The same 10 questions, the
same configuration as the m5d baseline: `qwen2.5:7b-instruct-q8_0`, temperature 0, k=1,
routing none, floor 0.62.
- **Unchanged** (diffed): the query path, the prompt and the model; the other nine
  documents' chunks are byte-identical.
- **The one variable:** the 02 document. Same figures, verbatim. Its tables are now titled
  with their scope.
- **The floor:** re-derived by Rule C on the new corpus it is still 0.617, so the controlled
  run and the deployable run are the same run.

| | baseline (old "2. Transfers") | m9 (scope-titled tables) |
|---|---|---|
| S-01 Uganda MTN wallet, KES 10,000 | **WRONG** "KES 33" (0.741) | **declined by the model**, source SEND MONEY WITHIN KENYA (KES) (0.787) |
| S-02 Tanzania M-Pesa | **WRONG** "KES 15" (0.736) | **declined by the model**, source SEND MONEY WITHIN KENYA (KES) (0.782) |
| S-10 joint-account stamped statement | **WRONG** "KES 200 per month covered" | **WRONG**, unchanged, source ACCOUNT MAINTENANCE … ONLY (KES) |
| other 7 | declined | declined (all 7 hold) |

**Outcome by the committed rule: MOVED.** 2 of 3 fixed, none broken.
- **Demonstrated for S-01 and S-02:** both flipped from a wrong figure to a model refusal,
  with the scope-titled table as the retrieved source.
- **Not fixed: S-10.** A title listing the accounts covered ("… ONLY") did not stop the
  model applying the Everyday column to an account the table does not name. A title that
  states a country or a channel worked here; an exclusive list of account types did not.

## Limits

- **Two questions flipped.** It is a controlled result on two observations, deterministic at
  temperature 0 but not repeated across documents or models. It demonstrates the mechanism;
  it does not measure a rate.
- **The new form costs retrieval elsewhere.** On the calibration set, 3 of 45 answerable
  questions now retrieve a wrong section:
  - C-A06 (stamped statement) gets the guide's preamble;
  - C-A07 (RTGS) gets the TRANSFER LIMITS table;
  - C-A08 (another bank's ATM) gets Card controls.

  Positives went 40 → 37. Scope marking and retrieval quality are not free of each other.
- **Fragmentation.** Real documents fragment facts across tables, and the old flat corpus did
  not. Equity separates limits from fees, and so does our guide now. E-A04 and K-04 are
  two-section questions at k=1 **by construction**. The single-source contract will bite more
  often on realistic documents than every earlier measurement suggested: the old corpus
  flattered it.
