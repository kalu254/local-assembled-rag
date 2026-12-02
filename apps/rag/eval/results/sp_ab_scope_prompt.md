# Scope instruction in the prompt: results

**Conditions.**
- **Setup:** design committed first (51eb906). Defaults only (k=1, routing none, Q8,
  temperature 0, floor 0.62); the prompt is the only variable.
- **Baseline:** the fresh run reproduced the earlier `/query` answers **word for word on all
  44 questions**, so the harness is the real path and the baseline verdicts carry over.
- **Verdicts:** by hand, in `sp_ab_judgements.json`. `heldout_routing` is **contaminated** and
  is used only to compare the two prompts on the same questions.

| | baseline | scope prompt |
|---|---|---|
| scope probe (10): WRONG / declined | 3 / 7 | **3 / 7** |
| `heldout_routing` answerable (26): C / P / W / R | 7 / 6 / 1 / 12 | 10 / 7 / **3** / 6 |
| `heldout_routing` should-refuse (8): refused | 6 | 6 |

**Gate A FAILS.** Fixed: 0 of the 3 scope failures. S-01 (Uganda, KES 33) and S-02
(Tanzania, KES 15) are unchanged. S-10 is now stated outright: "a stamped statement … for a
joint account costs KES 200". R-R06 (Mula Teen) is the same.

**Gate B FAILS.** CORRECT 7 → 10, but WRONG 1 → 3. The new WRONG answers:
- R-N05: applies the new-device KES 10,000 limit to a Tier 1 question.
- R-M10: "you can send KES 350,000 … within the daily limit for Tier 2" (it is 300,000).

## Reading

- **The instruction does not reach the failure.** The model declines where the scope gap is
  obvious in the source (Tier 4, Mula Teen dormant fee: "the sources do not cover a Mula Teen
  account"). It does not decline where the gap is a country or an account type the table never
  mentions. There, nothing in the source looks out of scope to it.
- **The counterweight worked, in the wrong direction.** "When the sources do cover what is
  asked, answer from them in full" halved refusals (12 → 6). It recovered real answers (R-N04,
  R-N06, R-N11, R-N14) and also produced new numeric misreadings. The trade we have seen all
  along (fewer refusals, more wrong) reproduces under a fifth lever.
- **This was the last tuning attempt.** Five levers have now failed to make the stack both safe
  and useful: prompt wording, quantisation, number of sources, table routing, and a scope
  instruction. The remaining question is architecture, not configuration.
