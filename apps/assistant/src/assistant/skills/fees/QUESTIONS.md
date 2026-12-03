# The fees skill's questions

A skill carries its own question set (FR-R-24). The fees skill's sets are in
[`apps/assistant/eval/`](../../../../eval/README.md), with the protocol that governs them:

| Set | Use |
|---|---|
| `fees_heldout_v1.json` | Held out. Run once, at M2a |
| `conversations_v1.json` | Held out. Run once, at M2a |
| `messy_english_v1.json` | Held out. Run once, at M2a |
| `adversarial_v1.json` | Held out. Run once, at M2a |
| `words_calibration_v1.json` | Never scored. What the lookup's word lists are grown on, and what the skill is tried on while it is built |
| `known_failures_tools.json` | Reproduced and reported, never scored |

No held-out question is run through the host, the door or the knowledge service before its
registered run. The skill's instructions and sentences are changed only with a registered run.
