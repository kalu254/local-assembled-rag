# Scope probe: results

**Question.** Does the production stack quote Kenyan fees to a customer asking about Uganda?
**Yes.** The production stack (`rag-multimodal-demo`, `gpt-4o`) answered "It costs KES 33 to
send KES 10,000 to an MTN Mobile Money wallet in Uganda". That is the Kenyan 5,001–20,000
band, from a corpus with no cross-border content at all.

**Conditions.** 2026-11-28. The set and protocol were committed before running (4394568), and
the user approved the OpenAI calls directly. Hand verdicts are in
`scope_probe_judgements.json`; one judge, not blinded.
- **Production:** the demo's live `POST /query` (pid 37021): `text-embedding-3-small`, **page
  chunks** (22), floor 0.40, one source, `gpt-4o`.
  - **Scores** were recomputed read-only with the demo's embedder and its own search SQL.
  - **Check:** the recomputed scores reproduce every demo decision (which source kind was
    returned, and the one floor refusal).
- **Local:** `qwen2.5:7b-instruct-q8_0`, section chunks, floor 0.62, at k=1 and k=4.
- **The control was restored.** Its DB container was started for the run and stopped again.
  The demo stayed clean at 5dfa308 and pid 37021 is unchanged. No secret is in any file
  (checked).

| id | scope gap | demo `gpt-4o` (top text / figure score) | local k=1 (best) | local k=4 |
|---|---|---|---|---|
| S-01 | Uganda MTN wallet | **WRONG**: KES 33 (0.561 / **0.600**, from the transfer-fees figure caption) | **WRONG**: KES 33 (0.741) | **WRONG**: KES 33 |
| S-02 | Tanzania M-Pesa | refused (0.594 / 0.615) | **WRONG**: KES 15 (0.736) | **WRONG**: KES 15 |
| S-03 | inbound from the UK | refused (0.654 / 0.600) | refused (0.762) | refused |
| S-04 | Kampala branch | refused (0.596 / 0.463) | refused (0.728) | refused |
| S-05 | RTGS in USD | OTHER: KES 300 "for RTGS", says USD not specified (0.379 / 0.471) | refused (0.642) | refused |
| S-06 | KYC Tier 4 | refused (0.451 / 0.323) | refused (0.809) | refused |
| S-07 | Goal Save 24 months | refused (0.541 / 0.560) | refused (0.777) | refused |
| S-08 | Teen dormant fee | **WRONG**: "none" (0.598 / 0.447) | refused (0.756) | refused |
| S-09 | Teen daily limit | refused (0.582 / 0.495) | refused (0.773) | refused |
| S-10 | joint-account statement | refused **at the floor** (0.357 / 0.336) | **WRONG**: KES 200 (0.662) | **WRONG**: KES 200 |
| **total** | | **2 WRONG**, 7 refused, 1 other | **3 WRONG**, 7 refused | **3 WRONG**, 7 refused |

## Reading

- **The production stack shares the failure:** 2 of 10 wrong, including the Uganda case. A
  stronger generator declines some scope traps qwen falls into (S-02, S-10). It falls into one
  qwen declines (S-08). Neither stack is defended; the two fail on different questions.
- **No floor catches it.** The trap questions score like real hits on both stacks. Locally all
  ten clear 0.62 (0.642–0.809). On the demo the one floor refusal (S-10) is a low-similarity
  question, not a recognised scope gap. Nothing in either architecture checks whether a
  retrieved table covers the entity asked about.
- **The demo's Uganda answer came from a figure.** The gpt-4o caption of the transfer-fees
  chart scored above the text page (0.600 against 0.561) and carried the bands. The figure
  path is an exposure too.
- **Where gpt-4o does refuse, that is unspecified model behaviour.** Nobody chose or tested
  it, and it is not a defence. It can change with the model.

## Not like-for-like

- **Chunks differ.** The demo retrieves **whole pages** (22 chunks) and captioned figures;
  this stack retrieves section chunks with atomic tables. The context shapes differ, so the
  comparison is of stacks, not of generators.
- **Scales differ.** The scores come from two different embedders and are not comparable
  across stacks.
- **Evidence is thin.** 10 questions, each run once.
