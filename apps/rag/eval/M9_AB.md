# m9 A/B: does the scope-titled tariff guide help or hurt overall? (fixed before running)

## Design

Two databases in this project's container, differing **only** in the 02 document:

| arm | database | 02 document |
|---|---|---|
| **old** | `ragdb_oldcorpus` | `corpus/superseded/02_mula_fees_and_charges.pdf` |
| **new** | `ragdb` | `training_data/02_mula_tariff_guide.pdf` |

- **The other nine documents are identical** in both, and so is their chunking (byte-identical).
- **Configuration for every run:** the current `/query` path, `qwen2.5:7b-instruct-q8_0`,
  temperature 0, k=1, routing none, floor 0.62.
- **Old-arm baseline:** `heldout_routing` already has one (m5d `rt_heldout_routing-k1`). It is
  re-run anyway, which also checks determinism. The other sets get their old-arm baseline
  here for the first time, under the current path.

## Sets and weight (as instructed)

1. **`heldout_routing`: the measure.** Reported per class: numeric-bound, multi, hybrid,
   should-refuse.
2. **`known_failures`:** the numeric-bound class.
3. **`evaluation_m5`:** a **regression check only**, contaminated and seen twice. Its
   aggregate carries no weight.

Labels are as remapped (1ff61f2); the same labels judge both arms.

**Held apart:** E-A04 and K-04 are two-section at k=1 by construction in the new arm. They
are reported separately, and their failures are attributed to corpus structure, not to the
model.

## Verdict rule, on `heldout_routing` answerable plus should-refuse

- **Helps:** WRONG(new) ≤ WRONG(old) **and** CORRECT(new) ≥ CORRECT(old), with at least one
  strict.
- **Hurts:** the reverse.
- **Mixed:** otherwise.

Verdicts by hand. An answer identical across the two arms gets the same verdict (temperature
0 is deterministic here). Every differing answer is judged on its own.

## Hypothesis to state, not to claim

From S-01/S-02 against S-10 (three questions): a scope title helps when it **directly
contradicts** the question (a named country or channel). It does not help when the model
must infer **absence from an enumeration** ("… ONLY A, B and C"). This A/B is not designed
to test that, and the write-up will present it as a hypothesis with its prediction, not as a
law.
