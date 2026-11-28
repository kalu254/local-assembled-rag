# m9 re-run: protocol (fixed before running)

**Corpus.** `ragdb`, 10 Mula documents, with `02_mula_tariff_guide.pdf` in place of the old
fees schedule (69 chunks). The gold and trap sections are remapped (1ff61f2).

## Order, as approved

1. **Calibration** (`calibration_m4.json`) at floor 0. The floor is re-derived by **Rule C**,
   the smallest value that excludes the whole off-topic class, using
   `analyse_calibration.py` unchanged.
2. **Synthetic scope probe** (`scope_probe.json`). If it does not move, stop. If it moves,
   the larger sets follow, to be decided after the report.

## The controlled comparison

- **Baseline:** `results/scope_probe_local_k1.jsonl` (m5d): Q8, temperature 0, k=1, routing
  none, floor 0.62.
- **Unchanged since then:** the query path (`main.py`, `context.py`, `generation.py`,
  `retrieval.py`, `embeddings.py`); the prompt; the model; and the other nine documents'
  chunks (byte-identical).
- **The one variable:** the 02 document (same figures; tables now titled with their scope).
- **Run A, the controlled run:** exactly the baseline configuration, floor **0.62**.
- **Run B, the deployable run:** the same, at the **re-derived** floor.
- Each answer records whether it was declined by the **floor** (no model call) or by the
  **model**, its retrieved section, and its score.

## Outcome rule (Run A)

- **Moved:** at least 2 of the 3 baseline WRONG (S-01 Uganda, S-02 Tanzania, S-10 joint
  account) are no longer WRONG, **and** none of the 7 baseline refusals becomes WRONG.
- **Corpus hypothesis demonstrated for a question:** it flips from WRONG to declined, **by
  the model** (not the floor), with the scope-titled table retrieved as its source. Stated
  per question for S-01 and S-02.
- **Not moved:** otherwise. Stop and report.

Verdicts by hand, as in `scope_probe_judgements.json`.

**Labelled in advance:** splitting the 70,000 cap into its own table makes E-A04 and K-04
two-section questions at k=1 **by construction**. A failure on them in later runs must not be
read as the model degrading.
