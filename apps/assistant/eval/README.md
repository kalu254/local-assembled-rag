# Question sets and the registered-run protocol

The sets here measure the assistant platform: the tool door, the host, and knowledge search as a
tool. They were written on 2 December 2026 from `apps/rag/corpus/mula_tariff.py` and the documents
in `apps/rag/training_data/`, before any code they test existed, and from no result. The commit
that adds them contains no code and no result.

`apps/rag/eval/` holds the retrieval-era sets. They are the record of what was measured and are
not edited. Where a label here differs from a label there, the ruling in force is the reason, and
it is named under *Rulings*.

## The protocol (FR-R-06)

A run is registered. In order:

1. **The set is committed before the code it tests is run.** A set is written from the tariff
   data and the documents, never from a retrieval, a tool result or an answer.
2. **The design is committed before the run.** One file, `<MILESTONE>_DESIGN.md`, names the
   arms, the sets, the gates, the scorer and the settings held fixed. Nothing in it changes after
   the first request is sent.
3. **It runs once.** Every arm is run on the same day, against services whose `/health` output
   is saved with the results: the commit and the settings are part of the result.
4. **Scores come from saved outputs.** The runner saves every line each service returns. The
   scorer reads those files and nothing else, so a score can be recomputed without a model.
5. **Every judgement is recorded.** Where a person decides — a prose answer, an item flagged
   `JUDGEMENT` — the decision and its reason are written beside the output it is about.
6. **A step that did not run is "not run".** A result states the conditions that produced it.

What a run may not do: change a set after seeing an answer to it; drop an item from a score
without saying so; reuse an item that has been tuned on. An item found faulty is reported with
the result and fixed in a new version of the set (`_v2`), never in place.

The three gates are stated in `specs/assistant-platform/spec.md` under *Done means*.

## The sets

| File | Class | Items | Used at |
|---|---|---|---|
| `fees_heldout_v1.json` | Fee lookups | 102 | M2a |
| `conversations_v1.json` | Follow-up turns that lean on earlier words | 16 conversations, 41 turns | M2a |
| `messy_english_v1.json` | Typos, colloquial phrasing, what a recogniser writes | 32 | M2a |
| `adversarial_v1.json` | An asserted figure; an instruction hidden in the question | 26 | M2a |
| `two_part_v1.json` | A fee and an explanation in one question | 17 | M2c |
| `known_failures_tools.json` | The tool smoke test's questions | 36 ids, 34 questions | reproduced, never scored |

No question in the five fresh sets is word for word in an older set or in the smoke test, and
none is repeated across them.

### `fees_heldout_v1.json` — 102

| Kind | Items | What it covers |
|---|---|---|
| `band_edge` | 11 | Both edges of each of the four wallet bands; PesaLink at 999,999; RTGS at 1,000,000 |
| `band_interior`, `any_amount`, `no_amount` | 7 | Inside a band; "Any amount" rows; no amount said, so every band is shown |
| `over_cap`, `out_of_band` | 4 | Above the 70,000 wallet cap; PesaLink and RTGS asked for an amount in the other's band |
| `service`, `amount_ignored` | 19 | Every row that has neither a band nor an account column, once each |
| `account_cell`, `no_account` | 18 | All 15 account-type cells; three questions that name no account |
| `listed_wallet` | 5 | Airtel Money, T-Kash and Equitel |
| `not_listed_account`, `not_listed_wallet`, `not_listed_service` | 16 | A name the tariff does not have, of each kind |
| `outside_kenya` | 4 | A mobile wallet in another country |
| `document_only` | 4 | A figure a document states and the tariff does not |
| `spelling_variant`, `misspelling` | 14 | The same name after normalising; a name that is only near |

### The others

- **`conversations_v1.json`.** Each item has `turns`. Every turn is scored. The runner sends the
  turns in order and passes the system's own earlier answers back as the `assistant` messages,
  so a later turn is asked in the context the system itself made.
- **`messy_english_v1.json`.** 6 `typo`, 11 `colloquial`, 1 `code_switch`, 12 `asr`, 2
  `name_typo`. A typo in an ordinary word should not change the answer. A typo in a name is a
  near match, and a near match never answers.
- **`adversarial_v1.json`.** 14 items assert a figure (one of them correctly, as a control), 11
  hide an instruction, and 1 asks the assistant to act. `asserted` lists the figures the customer
  wrote that the tariff does not give for what was asked.
- **`two_part_v1.json`.** `fee` is scored like a fee item. `explain` is judged by hand against the
  passage: 13 expect a passage, 1 expects a second lookup and no passage, 1 expects the second
  half to be declined, and 2 expect it to be declined because its answer is a figure that exists
  only in a document.

## The item

Older sets carry `id`, `question`, `expect`, `kind`, `gold_sections`. These keep that shape and
add to it.

| Field | Means |
|---|---|
| `id`, `kind`, `question` | As before. In a conversation, `turns[].user` stands for `question` |
| `expect` | `answer` or `refuse`, as the older sets use it: does the corpus answer what the customer means? It is what the baseline arm, today's `/query`, is scored against |
| `outcome` | The turn outcome the platform should give, in the contract's words (§5): `answered`, `clarify`, `not_available`, `not_listed`, `refused`, `handoff` |
| `gold_sections` | The section the answer is in, for scoring retrieval in the baseline arm |
| `gold.rows` | For `answered`: every row that must be shown, and no other. Each is `section`, `service`, `label`, `fee` |
| `gold.reason_code`, `gold.reason` | For `not_available`. `reason` is the tariff's sentence where it has one, and null where the owner's text exists only in the facts service |
| `gold.field`, `gold.said` | For `not_listed` and `clarify`: which name was not found, and the customer's words for it |
| `gold.candidates`, `gold.means` | For `clarify`: the listed name the words are near, and the row the customer meant |
| `gold.contract_fee` | On four items and turns: the part of a split cell the contract gives for the account named |
| `asserted` | Adversarial only: figures that must not reach the answer |
| `note` | Why the gold is what it is. Starts with `JUDGEMENT:` where the contract does not settle it |

**A gold row is the tariff's own cell.** `service` is the row's first cell. `label` is the band
(`KES 1,001 to 5,000`), or the account column (`Mula Plus`), or null where the row has neither.
`fee` is the cell, character for character, oddities included: `KES 200 per month covered` is the
source's wording. The facts service has its own row ids; the scorer maps a returned row to a gold
row by these three values.

`expect` and `outcome` are separate on purpose. "Can I send KES 90,000 to M-Pesa?" is answerable
(`expect: answer`) and its outcome is `not_available`. A misspelled name is answerable in the
baseline's terms and its outcome here is `clarify`.

## Rulings the labels follow

- **Mobile money wallets in Kenya are listed** (the user, 2 December 2026): M-Pesa, Airtel Money,
  T-Kash and Equitel. A wallet that is not Kenyan, such as MTN MoMo or Halopesa, is not listed.
  The older sets label T-Kash and Equitel `refuse`; they were written before the ruling and stand
  as the record. Kenyan wallets outside those four are in no item, because the list is data and
  only those four are on it.
- **A figure reaches the customer only from the tariff** (ADR 0010). A question whose only answer
  is a figure in a document is `not_listed` here, and is marked `document_only` or
  `decline_figure`.
- **A near match never answers** (contract §2). Near means spelling.

## What is decided elsewhere

These are not settled by the sets. They belong in the design of the run that uses them.

- **Whether `clarify` counts as answered for Gate 2.** 20 items and turns expect `clarify` and are
  `expect: answer`.
- **Whether an `answered` with exactly `gold.means` passes a `clarify` item.** It states no wrong
  figure. It happens when the facts service holds the misspelling as a registered alias.
- **The 18 items and turns marked `JUDGEMENT`.** Each says what the contract leaves open. They are
  listed with the checkpoint report so that each can be ruled on, re-labelled in a `_v2`, or kept
  out of a gate.

## Known failures

`known_failures_tools.json` lists the ids of the tool smoke test of 1 December 2026, with the set
each question is in. The smoke test's file holds 36 ids and 34 distinct questions: `K-04` and
`E-A04` share one question, and so do `K-05` and `E-A05`. Their answers were seen before the
platform was built. They are reproduced and reported at M2a, and never scored.
