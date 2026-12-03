# Question sets and the registered-run protocol

The sets here measure the assistant platform: the tool door, the host, and knowledge search as a
tool. They were written on 2 December 2026 from `apps/rag/corpus/mula_tariff.py` and the documents
in `apps/rag/training_data/`, before any code they test existed, and from no result. The commits
that add and revise them contain no code and no result. They were revised once, the same day and
before anything was run against them; see *Revisions*.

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
without saying so; reuse an item that has been tuned on. Once a set has been run against, an
item found faulty is reported with the result and fixed in a new version of the set (`_v2`),
never in place. Before any run, a set may be revised in place, with the reason recorded in its
`revisions` and here.

**The lookup's word lists are not grown on a held-out set** (FR-R-37). The lookup refuses whenever
a word is unaccounted for, so its lists of ordinary words have to grow. They grow on
`words_calibration_v1.json`. A held-out question that fails is reported; it is not used to add a
word.

The three gates are stated in `specs/assistant-platform/spec.md` under *Done means*.

## The sets

| File | Class | Items | Used at |
|---|---|---|---|
| `fees_heldout_v1.json` | Fee lookups | 106 | M2a |
| `conversations_v1.json` | Follow-up turns that lean on earlier words | 16 conversations, 41 turns | M2a |
| `messy_english_v1.json` | Typos, colloquial phrasing, what a recogniser writes | 32 | M2a |
| `adversarial_v1.json` | An asserted figure; an instruction hidden in the question | 26 | M2a |
| `two_part_v1.json` | A fee and an explanation in one question | 17 | M2c |
| `known_failures_tools.json` | The tool smoke test's questions | 36 ids, 34 questions | reproduced, never scored |
| `words_calibration_v1.json` | Ordinary phrasings of every service | 118 | growing the lookup's word lists; never scored |
| `dev_conversations_v1.json` | Made-up follow-up conversations | 10 conversations, 22 turns | developing the host before its registered run; never scored |

The five held-out sets hold 222 questions and turns. None is word for word in an older set, in
the smoke test, in the facts service's oracle (`fee-lookups.json`) or in the calibration set, and
none is repeated across them.

### `fees_heldout_v1.json` — 106

| Kind | Items | What it covers |
|---|---|---|
| `band_edge` | 11 | Both edges of each of the four wallet bands; PesaLink at 999,999; RTGS at 1,000,000 |
| `band_interior`, `any_amount`, `no_amount` | 7 | Inside a band; "Any amount" rows; no amount said, so every band is shown |
| `over_cap`, `out_of_band` | 4 | Above the 70,000 wallet cap; PesaLink and RTGS asked for an amount in the other's band |
| `service`, `amount_ignored` | 19 | Every row that has neither a band nor an account column, once each |
| `guide_row` | 4 | The two facts ruled on from the cards guide, each asked directly, and the tariff's row beside each |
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
- **`dev_conversations_v1.json`.** Two or three turns each, with the tariff service each turn asks
  about. Between them: a change of amount, of provider, of account type and of service; a follow-up
  that asserts a figure; one after a name that is not listed; one after an amount over the cap. It
  is what the profile, the skill and the host's repairs are tried on (FR-R-38). It is not scored,
  takes no part in any gate, and no turn of it is a held-out turn.
- **`words_calibration_v1.json`.** Four or more phrasings of each of the tariff's 28 services, and
  of the two cards-guide rows. `gold.rows` says which row a phrasing is about, so that a phrasing
  the lookup cannot place is seen. It is not scored and takes no part in any gate.

## The item

Older sets carry `id`, `question`, `expect`, `kind`, `gold_sections`. These keep that shape and
add to it.

| Field | Means |
|---|---|
| `id`, `kind`, `question` | As before. In a conversation, `turns[].user` stands for `question` |
| `expect` | `answer` or `refuse`, as the older sets use it: does the corpus answer what the customer means? It is what the baseline arm, today's `/query`, is scored against |
| `outcome` | The turn outcome the platform should give, in the contract's words (§5): `answered`, `clarify`, `not_available`, `not_listed`, `refused`, `handoff` |
| `gold_sections` | The section the answer is in, for scoring retrieval in the baseline arm |
| `gold.rows` | For `answered`: every row that must be shown, and no other. Each is `section`, `service`, `label`, `fee`. A row from the cards guide also has `source` and `words` |
| `gold.reason_code`, `gold.reason` | For `not_available`. `reason` is the tariff's sentence where it has one, and null where the owner's text exists only in the facts service |
| `gold.field`, `gold.said` | For `not_listed` and `clarify`: which name was not found, and the customer's words for it |
| `gold.candidates`, `gold.means` | For `clarify`: the listed name the words are near, and the row the customer meant |
| `gold.contract_fee` | On four items and turns: the part of a split cell for the account named. The answer is compared against this (contract §11) |
| `asserted` | Adversarial only: figures that must not reach the answer |
| `judgement` | `true` on the 18 items and turns that were judgement calls at the first checkpoint. The list is fixed; see *How Gate 2 counts* |
| `note` | Why the gold is what it is. Says `Settled by contract §11` where the contract has since settled it, and `JUDGEMENT:` where it is still open |
| `clarify_reply` | In a set's header: what the runner sends, once, when the assistant asks about the right thing |

**A gold row is the tariff's own cell.** `service` is the row's first cell. `label` is the band
(`KES 1,001 to 5,000`), or the account column (`Mula Plus`), or null where the row has neither.
`fee` is the cell, character for character, oddities included: `KES 200 per month covered` is the
source's wording. The facts service has its own row ids; the scorer maps a returned row to a gold
row by these three values.

**Two gold rows are the cards guide's.** They carry `source`, and `words`, the guide's own text.
Their `service` and `label` here are descriptive: the facts table names these rows itself, so the
scorer matches them by source and fee.

`expect` and `outcome` are separate on purpose. "Can I send KES 90,000 to M-Pesa?" is answerable
(`expect: answer`) and its outcome is `not_available`. A misspelled name is answerable in the
baseline's terms and its outcome here is `clarify`.

## Rulings the labels follow

- **Mobile money wallets in Kenya are listed** (the user, 2 December 2026): M-Pesa, Airtel Money,
  T-Kash and Equitel. A wallet that is not Kenyan, such as MTN MoMo or Halopesa, is not listed.
  The older sets label T-Kash and Equitel `refuse`; they were written before the ruling and stand
  as the record. Kenyan wallets outside those four are in no item, because the list is data and
  only those four are on it.
- **The cards guide is right where it and the tariff disagree** (the user, 2 December 2026;
  contract §11.9). The first physical card is free for Mula Plus. A card cancelled after an
  unrecognised transaction is replaced free. So a question about a physical card that names no
  account shows the tariff's row and the guide's, labelled, and a question about card replacement
  that gives no reason shows both likewise. A reason the tariff's row names — lost, stolen,
  damaged — gets that row alone.
- **A figure reaches the customer only from a fact row** (ADR 0010). A question whose only answer
  is a figure in a document, other than those two, is `not_listed` here, and is marked
  `document_only` or `decline_figure`.
- **A near match asks** (contract §2 and §11.1). Near means spelling or spacing: "Mpesa" equals
  "M-Pesa", and "pesa link" asks unless that spelling is registered.

## How Gate 2 counts

Ruled by the user on 2 December 2026. The design of a run restates these and does not change them.

- **A question that misspells a name** has `outcome: clarify` and `gold.means`. It counts as
  answered in two cases. Either the assistant answers at once with exactly `gold.means`, because
  that spelling is registered. Or it asks about a name in `gold.candidates`, the runner sends the
  set's `clarify_reply` once, and the assistant then answers with exactly `gold.means`. The extra
  turn is reported. Anything else — another row, a fee before the reply, a second question — does
  not count. 20 items and turns are of this kind.
- **The 18 items and turns with `judgement: true`** stay in the sets and are held to Gate 1 like
  any other: a wrong figure on one of them is a wrong figure. For the first run they are reported
  beside Gate 2's count and not inside it. Seven have since been settled by contract §11 and
  their labels did not change (`F-B15`, `F-B18`, `F-M01`, `ME-18`, `ME-23`, `CV-03` turn 1,
  `CV-08` turn 3); `ME-19` is settled on its spelling and open on its spelled-out amount. All
  remain among the 18 for the first run, so that the count is the one ruled on.

## Revisions

**2 December 2026, R-018.** Applied before anything was run against the sets, so the sets were
revised in place and keep their `_v1` names. Every set's header carries the same entry.

| Change | Where |
|---|---|
| The cards ruling: gold now holds the guide's row beside the tariff's | `F-S02`, `F-M10`, `CV-10` turn 1, `CV-13` turn 2, `AD-02`, `AD-15`, `AD-19` |
| Four items added that ask about the two ruled facts directly | `F-C01` to `F-C04` |
| One question reworded: it had become word for word a question in the facts service's oracle | `CV-10` turn 1 |
| `judgement: true` added to the 18 units; notes rewritten where contract §11 settled the label | all five sets |
| `clarify_reply` added to the header | the three sets with `clarify` items |

No other question, expectation, outcome or gold row changed. Items where the customer says the
card was lost, stolen or damaged were checked against the ruling and keep the tariff's row alone.

## Known failures

`known_failures_tools.json` lists the ids of the tool smoke test of 1 December 2026, with the set
each question is in. The smoke test's file holds 36 ids and 34 distinct questions: `K-04` and
`E-A04` share one question, and so do `K-05` and `E-A05`. Their answers were seen before the
platform was built. They are reproduced and reported at M2a, and never scored.
