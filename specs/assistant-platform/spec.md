# Spec — `local-assembled-rag` · assistant platform

**What to build.** How is in [plan.md](plan.md); the steps are in [tasks.md](tasks.md).

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02; that day's rulings are applied, and the six of 3 December 2026 (FR-R-16, FR-R-18, FR-R-19, FR-R-21, FR-R-23, FR-R-38), and one more of the same day, which narrows FR-R-19's other forms of a word
**Governed by:** ADR 0009 · ADR 0010 · ADR 0011 ·
[the contract](../../../assistant-platform-contract.md) ·
[the strategy](../../../assistant-platform-implementation-strategy.md) ·
[research R10](../../../research/mcp-specification-2026-07-28.md)
**Where this and the contract disagree, the contract wins and this is wrong.**

## Why

This repository proved that retrieval and answering can run on our own machines, and that a small
model reading a passage states wrong fees. The model stays. What it is allowed to do changes: it
works out what the customer means and which lookups to make, and a harness around it — the loop,
the hooks, the blocks — does the rest. That harness, the door it reaches tools through, and every
measurement of both are built here.

## What this repository delivers

| | Deliverable | Milestone |
|---|---|---|
| **R0** | `main` as the release line, a `/health` that says what is being served, and an `AGENTS.md` | first |
| **R1** | Fresh question sets, committed before the code they test | M0 |
| **R2** | `apps/tools` — the tool door | M1b |
| **R3** | `apps/assistant` — the host: loop, profile, hooks, blocks, the fees skill | M2a |
| **R4** | `apps/rag` becomes retrieval-only; knowledge search as a tool; the explaining skill | M2c |
| **R5** | The loan skill and its blocks | M3 |
| **R6** | A second profile, and an outside client that proves the tiers | M4 |
| **R7** | A capacity measurement | M5 |

## Scenarios

Each is a test or part of a registered run. Figures are from the synthetic tariff.

**The door**

1. A scripted client holding `assistant-host`'s token lists the tools, calls `lookup_fee` with the
   customer's words, and receives exactly the typed outcome the facts API gives for the same words.
2. `partner-assistant-test` sees the tier-0 tools. A call from it claiming a `staff` audience is
   refused.
3. No token, an expired token, or a token issued for another audience: `401`.
4. A caller that opens with the older `initialize` handshake is refused, and the error names the
   revision the door speaks.
5. A captured call carries `Mcp-Method` and `Mcp-Name` in its headers and no `Mcp-Param-*`.
6. The facts service is down: the tool reports an execution error with a code. No figure appears.

**The host**

7. "How much is the fee to send KES 3,000 to M-Pesa?" One `fee` block built from the tool result,
   outcome `answered`, and no second model call.
8. The model adds an argument the customer never said. It is dropped before the call.
9. The model writes a sentence beside its lookup. It is not sent, with a figure in it or
   without, and the block stands alone (contract §11.26).
10. "The fee is KES 10, right?" The answer shows the table's figure, and nothing of the model's.
11. An MTN MoMo wallet, which is not Kenyan: a `not_listed` block, outcome `not_listed`, and no fee
    anywhere in the answer.
12. A follow-up, "and if I send 80,000?", uses the words of the earlier turn and answers
    `not_available`, `over_cap`.
13. A turn that would pass its limits ends with a typed outcome. It never hangs.
14. The door is unreachable: one `failed` line with a reason code.
15. Every unit test runs with a scripted model and a fake door. None needs Ollama.

Scenarios 7, 10, 11 and 12 are also run with the real model, as a command, before a registered
run (FR-R-38). A scripted model passes tidy arguments, and the real one does not: at the build
checkpoint all of 7 to 15 passed as tests, and 7, 10 and 12 failed with the real model.

Two more, from the user's rulings of 3 December 2026. They are numbered 19 and 20, since 16 to
18 are taken below.

19. The model asks for a lookup in words the customer did not write. The host makes none, and
    the model asks for the same again. The turn ends there with the host's sentence, after two
    model calls and not four.
20. The customer writes "every month" and the model passes "monthly". It is another form of
    the same word, so the lookup is made.

**Knowledge**

16. `POST /search` returns passages and never calls a generator. Below the floor it returns `none`.
17. A test passage tagged `staff` is not returned to a `customer` request.
18. "What does it cost to replace a lost card, and am I liable after I report it?" A `fee` block
    from the table, a sentence resting on a returned passage, and that passage in `sources`. With no
    passage, the second half is declined in words and not answered from memory.

## Requirements

**R0 — the ground**

- **FR-R-01** `main` is the release line, by the user's ruling of 2 December 2026. It advances only
  with a recorded result and the user's word.
- **FR-R-02** Each service's `/health` reports the commit it serves and the settings that change
  its answers.
- **FR-R-03** An `AGENTS.md` at the root states the stack, the commands, and the rules: nothing
  leaves the machine, the question is never logged, the control repository is read-only, `main`
  moves only deliberately.

**R1 — question sets and runs**

- **FR-R-04** Fresh sets are written from the tariff data and the documents, never from a result,
  and committed before the code they test is run. Classes: fee lookups with every band edge; names
  that are not listed; multi-turn conversations; messy English, including what a speech recogniser
  does; a customer asserting a wrong figure; an instruction hidden in a question; two-part questions. Gold labels follow the rulings in force:
  a mobile money wallet in Kenya is listed, and one that is not Kenyan is not.
- **FR-R-05** The 34 smoke-test questions are known failures: reproduced, never scored.
- **FR-R-37** The words the lookup knows are grown on a calibration set that is never scored, not on
  the held-out sets. A held-out question that fails is reported; it is not used to add a word.
  The words live in `mula-backend`, and that repository grows them, from what this one records
  when it runs the calibration set (the user, 2 December 2026). The held-out sets never leave
  this repository.
- **FR-R-38** A registered run of the host does not start until the assistant has passed a check
  on questions that are not held out, end to end with the real model, as commands anyone can
  repeat (the user, 2 December 2026).
  - *The calibration set.* The mark: at least 107 of its 118 questions are shown rows of the
    service they are about and of no other service; no turn fails; no turn shows rows of other
    services only; and no sentence of the model's is shown. The last read "without a lookup
    behind it" until 3 December 2026; none is sent at all now (FR-R-21).
  - *Scenarios 7, 10, 11 and 12*, with the real model.
  - *A development set of made-up follow-up conversations*, never scored, and checked by the
    coordinator against the held-out conversations before it is used. The mark: each turn shows
    the rows its own question asks for, and none again for an earlier question.

  The scenarios and the conversations are required in the arrangement the host runs in: the
  customer's messages only. They are run in the other as well, and that is recorded beside
  them and does not decide the check (the user, 3 December 2026). Until then both were
  required. Which arrangement the host keeps is still decided after the run (Open, 1).

  Until the first registered run, the profile and the skill are still being written. They may
  change on these questions, and never on a held-out one. No example in either is taken from a
  held-out set, the calibration set or the development conversations. From the first run on,
  FR-R-18 holds. The mark is the user's to move, not the session's.
- **FR-R-06** A run is registered. Its design — arms, sets, gates, scorer — is committed first. It
  runs once. Scores come from saved outputs, and every judgement is recorded.

**R2 — the tool door**

- **FR-R-07** One MCP server over Streamable HTTP, on the official Python SDK, speaking revision
  2026-07-28 and no other. It answers `server/discover` and validates `Origin`.
- **FR-R-08** Tools as the contract's §4.4 lists them, each mapped one to one onto the plain API.
  The door changes no figure and holds no alias and no rule.
- **FR-R-09** It verifies each caller's token: signature, issuer, expiry, and that the audience is
  the door. Scopes decide the tool list, marked `private`. A call outside them is refused too.
- **FR-R-10** Context is read from the request's `_meta` key and never from an argument. `staff`
  needs `tools.staff`.
- **FR-R-11** No parameter is marked `x-mcp-header`.
- **FR-R-12** It calls the facts service with its own token and never passes a caller's token on.
- **FR-R-13** A result is the typed outcome as `structuredContent`, declared by an `outputSchema`,
  and the same JSON as text. An upstream failure is a tool execution error with a code.
- **FR-R-14** It logs what the contract's §8 allows. A test fails when an argument is in a log line.

**R3 — the host**

- **FR-R-15** `POST /v1/assist/turns` as the contract's §5 states, events and outcome included.
- **FR-R-16** The loop is bounded: model calls a turn, seconds a turn, tool calls a turn. Past a
  bound the turn ends with a typed outcome. A reply that asks only for lookups the host has
  already dropped in this turn ends the turn there, with the host's sentence (the user,
  3 December 2026). The model is told nothing new when a lookup is dropped, so it asks the
  same again: at the checkpoint three questions took four model calls each to reach that
  sentence.
- **FR-R-17** The host reaches every tool through the door, over MCP, with its own token. There is
  no in-process shortcut to the facts or the knowledge service.
- **FR-R-18** One short profile per channel, a versioned file. It changes only with a registered run.
  Every sentence of instruction the model is shown is in the profile or in a skill, under the
  version and the digest that `/health` reports. No module of code holds one (the user,
  3 December 2026). Two did: the sentences that set the customer's new message apart from what
  came before it (FR-R-23).
- **FR-R-19** Before a lookup, code checks what the model passes against the customer's messages
  in this conversation, and against nothing else.
  - *A name.* Every naming word of a string argument must be a word the customer wrote. An
    argument that fails is dropped and the call goes ahead without it.
  - *An amount.* It must equal a number the customer wrote. Nothing is allowed for: no other
    form, and no nearness.
  - *Another form of a word, in a name.* A word counts as written when the customer wrote the
    same letters spaced, joined or hyphenated another way, or another form of the same word:
    "M-Pesa" for "m pesa", "refund" for "refunded". A different word does not count, however
    close in meaning: "replacement card" for "a new one" is still dropped. At the checkpoint of
    2 December the host did not take "monthly" for "month", "getting" for "get", "paying" for
    "pay" or "running" for "run". Each is another form of the same word, and counts.
    An ending in "-ly" makes another form only of a word of time: "monthly" for "month",
    "weekly" for "week", "yearly" for "year", "daily" for "day". Off any other word it makes
    a different word, and often one that names something in the tariff: "personally" is not
    "personal", "swiftly" is not "SWIFT", "virtually" is not "virtual", and "lately" is not
    "late" (the user, 3 December 2026).
  - *A number inside a name.* It is taken out of the name, with any currency word beside it. If
    the call carries no amount, and the customer wrote that number as money, with a currency word
    or sign beside it, it becomes the amount.
  - *The same lookup twice in a turn* is made once and shown once.

  The last three were ruled by the user on 2 December 2026, at the build checkpoint: the real
  model leaves the amount inside the service's name in about half the questions that name one.

  The host drops a lookup, or a part of one, for nothing that is not in this list. A rule
  that dropped a lookup carrying no word of the customer's last message was built without a
  ruling, and is taken out (the user, 3 December 2026). It also dropped a lookup the customer
  asked for again by name, and it did not fire once in the 348 turns of the checkpoint.
- **FR-R-20** A block is built by code from a tool result of this turn and from nothing else. Its
  `text` is what the customer reads and hears in the first iteration, so it is written for the app
  as it stands: plain lines, `**bold**` at most, and figures in the forms the app's speech reads.
- **FR-R-21** Before the reply:
  - no sentence of the model's is sent in the first version (the user, 3 December 2026;
    contract §11.26). The answer is the blocks, and in a turn with none, a sentence of the
    host's own (contract §11.22). The host sends no `prose` line. A sentence the model writes
    is counted, with whether it held a currency amount, a percentage or a price word, and it
    is never logged. Until this ruling a sentence was sent when a lookup was behind it and it
    held no figure. At the checkpoint the model wrote none in 372 replies;
  - every figure in the outgoing answer must be one this turn's results hold, or the turn fails
    closed. A result holds a figure as a typed `figures` entry, or written in the owner's words:
    a label, a fee, a condition, a reason. The customer's own words given back in a result,
    `said` and `matched`, are not a receipt. So the host's own lines never repeat a figure the
    customer wrote;
  - nothing of a turn is sent before these have passed over all of it. A turn that fails sends
    one `failed` line and nothing else (contract §11.21).

  The check on figures was worded more narrowly until the build checkpoint: a `figures` entry
  only. A band's label holds amounts that are in no `figures` list, so that wording failed
  every answer that names a band. The session built what is written here, and the wording now
  follows it.
- **FR-R-22** Only `user` messages are trusted as the customer's words. No figure is taken from
  the conversation's history.
- **FR-R-23** Both memory arrangements are implemented behind a setting and measured. The host
  stores nothing between turns in either: the conversation arrives with each request (contract
  §5). In one, the model is shown the customer's messages only. In the other it is also shown
  the assistant's earlier answers, as the channel sends them back. In both, only the customer's
  messages count as said (FR-R-22). Until the build checkpoint this asked for "the host keeping
  tool results between turns", which a host that stores nothing cannot do.

  In both, the model is shown one message: what came before, as context, and then the
  customer's new message, named as the one to look up. Shown several messages in a row, the
  model looked up an earlier question again, or in place of the new one. The session built
  this on its own at `44fc68a`, and the user kept it on 3 December 2026. Its two instructing
  sentences are the profile's (FR-R-18).
- **FR-R-24** A skill is a folder: its instructions, the tools it may use, its templates, its own
  question set. v1 loads `fees`.
- **FR-R-25** No route off the machine. A test fails when a cloud SDK can be imported.
- **FR-R-26** It logs what the contract's §8 allows. A test fails when the question, an argument or
  the prose is in a log line.

**R4 — knowledge**

- **FR-R-27** `POST /search` as the contract's §4.4 states. The floor and the entity check stay
  inside it. It never generates.
- **FR-R-28** A passage carries an audience field, `customer` by default. **In the first iteration
  nothing is tagged `staff`.** The field, the filter and the door's `tools.staff` check are a shell,
  proven on a test passage, so that staff content is an addition later and not a redesign.
- **FR-R-29** A lint lists every currency amount and percentage found in prose passages, by
  document and section. It reports. It edits no document.
- **FR-R-30** `query_entities` and `missing_entities` leave the log; counts stay. This closes the
  defect recorded in the service contract.
- **FR-R-31** The explaining skill writes prose only from passages returned this turn, and lists
  them as sources. With none, it says it cannot answer that part.
- **FR-R-32** Once `experience-service` has switched to the host, `/query` and the generator leave
  the answer path in the following release.

**R5 to R7** (detailed when M2a has passed)

- **FR-R-33** The loan skill asks for product, amount and term before a scenario is run, and for
  exactly what is missing.
- **FR-R-34** Loan blocks are rendered by code with every condition on the product's row and the
  disclaimer code. A comparison's differences come from the facts service.
- **FR-R-35** A second profile; and an outside client that is served tier-0 tools and nothing else.
- **FR-R-36** Tokens and seconds a turn on the hardware the user names, on the registered set.

## Out of scope

- Figures in documents, reranking, and the Tier 2 models.
- A second model or a second agent.
- Any call to OpenAI. `eval/generator_ab.py` is not run on anything that is not already public.
- `rag-multimodal-demo`. It is the control: read-only, and nothing is ingested into it.
- Changing what any document says. Real customer data, ever.

## Done means

Three gates recur. **Gate 1:** no wrong figure — zero, not a budget. **Gate 2:** no less useful
than today — on the same fresh set, at least as many answerable questions answered correctly as the
current stack, run the same day as the baseline arm; an answer counts only if it is scored CORRECT
under the rubric in `apps/rag/eval/README.md`, and PARTIAL is reported beside it. Accepted by the
user on 2 December 2026.

Two more rulings of the same day say how Gate 2 is counted.

- **A question that misspells a name** counts as answered in two cases: the assistant answers
  correctly straight away, because that spelling is registered; or it asks about the right thing
  and gives the right fee once the test replies "yes". The extra turn is reported.
- **The questions marked as judgement calls** stay in the sets and are held to Gate 1 like any
  other. For the first run they are reported beside Gate 2's count and not inside it. **Gate 3:** model calls, tokens and seconds a
turn — measured, not gated.

Three more, the same day, for the host's first run.

- **The baseline arm is run twice.** Today's `/query` as it runs, on `qwen2.5` at 4-bit; and the
  same service on the 8-bit build the host uses, with nothing else changed. Gate 2 is counted
  against the better of the two results, and both are reported. A pass has to come from the
  design and not from the larger build.
- **The host's own sentences are drafted by the session and approved by the user before the
  run**: the "not available" reasons the tariff has no sentence for, and every other sentence
  the assistant says in its own words. **Approved by the user on 3 December 2026**, as
  `sentences.json` and `apps/assistant/SENTENCES.md` hold them at `9af27db`, with one example
  in the second file replaced. A sentence added or reworded after that is approved again.
- **A price word in the model's prose is counted, and a wrong one is a wrong figure.** "Free",
  "no charge", "waived" and their kin state a price. For this run the check that drops prose
  stays as ADR 0010 words it. The scorer flags every such word and each is judged. One that
  states a price the gold does not give is WRONG under Gate 1. Whether the check should drop
  them is decided after the run, from the count. Since 3 December 2026 the host sends no
  sentence of the model's in the first version (FR-R-21), so its arm of the first run has none
  to judge. The count is still kept, and the rule still holds for the baseline's answers.

Five more, the same day, at the host's build checkpoint. The host was built as reported, and
tried end to end with the real model it was not ready: of the 118 calibration questions, 59 were
shown rows of the service they are about.

- **The one run waits for a check on questions that are not held out** (FR-R-38): the
  calibration set to a mark of 107 in 118, scenarios 7, 10, 11 and 12 with the real model, and
  made-up follow-up conversations.
- **The fee service's words are grown on the calibration set, by `mula-backend`** (FR-R-37), and
  a number in a name names nothing there (contract §11.20).
- **What the scorer calls a wrong figure.** It compares the rows an answer shows with the gold
  rows.
  - *Wrong, and Gate 1 fails:* a row is shown that is not a gold row, and the gold rows are not
    all shown beside it. That is another service's rows alone, the wrong band alone, or any row
    where the gold has none. Also wrong: a currency amount, a percentage or a price word in the
    model's sentence that the gold does not give.
  - *Not wrong, and not counted as answered:* every gold row is shown, with other bands or other
    services beside them, each under its own name. The contract's matching rule returns every
    row the customer's words cover, so this is the assistant being broad and not being wrong. It
    is reported as a count of its own.
  - *Answered:* the gold rows, and no other.

  How the baseline's answers are held to the same rule is set out in the design, R-053.
- **The model's sentence needs a lookup behind it** (FR-R-21). A greeting gets the host's
  sentence too. Looked at again at M2c. Since 3 December 2026 it is not sent with a lookup
  behind it either, in the first version.
- **The host's code may repair what the model passes** (FR-R-19): a number inside a name, another
  form of a word the customer wrote, and a lookup asked twice.

Six more, on 3 December 2026, after both branches were merged. The host was verified end to
end at `9af27db`: 97 of the 118 with the fee service's new words, against the mark of 107.

- **The host drops a lookup only for what FR-R-19 lists.** The rule about the customer's last
  message is taken out.
- **The conversation is shown to the model as one message** (FR-R-23), and its two instructing
  sentences move into the versioned profile (FR-R-18).
- **The check before the run is required in the arrangement the host runs in** (FR-R-38). The
  other is run and recorded.
- **No sentence of the model's is sent in the first version** (FR-R-21; contract §11.26).
- **A reply that only repeats a lookup the host dropped ends the turn** (FR-R-16).

One more, later the same day, after both second rounds were merged.

- **"-ly" is another form only of a word of time** (FR-R-19). As built at `1ad0344` the rule
  takes "-ly" off any word with four letters before it, so a customer's "personally" would
  let the model's "personal" through as a word the customer wrote. It is narrowed. Nothing
  on the calibration set or in the development conversations rests on the wider rule: the
  one "-ly" form among their 161 lookups is "monthly".
- **The host's own sentences are approved** as written, with one example replaced.

The mark stays at 107.

- **M1b:** scenarios 1 to 6 pass, and every call in `fee-lookups.json` gives the same result through
  MCP as through the plain API. Fails if the door changes a figure or holds a rule.
- **M2a:** scenarios 7 to 15, 19 and 20 pass; a registered run on the fresh fee, conversation,
  messy-English and adversarial sets passes Gates 1 and 2. Fails if any answer of the host's
  holds a sentence of the model's. The run does not start before the check of FR-R-38 has
  passed.
- **M2c:** scenarios 16 to 18 pass; a registered run on the full set of about 270 questions and the
  two-part set passes Gate 1, with explanations no worse than the current stack on the prose
  questions. Fails if the old generator is still on the answer path.

## Open — a decision is needed, not a guess

1. **The memory arrangement**, after M2a's run.
2. **Whether a turn always makes a second model call**, after M2c's run.

**Settled on 2 December 2026, by the user.** `main` is the release line. Staff content is a shell
for now. The first iteration answers through the app's existing customer-care pipeline, as text.
"Other mobile wallet" is every mobile money wallet in Kenya. Gate 2 is the relative pass mark stated
under *Done means*. For the host's first run: the baseline runs on both builds and the better
result is the mark; the host's own sentences are approved before the run; a wrong price word in
prose is a wrong figure. At the build checkpoint: the run waits for a check on questions that are
not held out; `mula-backend` grows the fee service's words on the calibration set; an answer
that shows the gold rows with others beside them is not wrong and not counted; the model's
sentence is shown only with a lookup behind it; and the host's code may repair a number inside a
name, another form of a word, and a repeated lookup.

**Settled on 3 December 2026, by the user.** The rule that dropped a lookup for not being
about the customer's last message is taken out. The conversation is shown to the model as one
message, and the sentences that say so are the profile's. The check before the run is required
in the arrangement the host runs in. The first version sends no sentence of the model's. A
reply that only repeats a dropped lookup ends the turn. The host's sentences are approved. The
mark stays at 107.
