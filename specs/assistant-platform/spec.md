# Spec — `local-assembled-rag` · assistant platform

**What to build.** How is in [plan.md](plan.md); the steps are in [tasks.md](tasks.md).

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02; that day's rulings are applied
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
9. The model writes a figure in its sentence. The sentence is dropped and the block stands alone.
10. "The fee is KES 10, right?" The answer shows the table's figure. The prose holds none.
11. An MTN MoMo wallet, which is not Kenyan: a `not_listed` block, outcome `not_listed`, and no fee
    anywhere in the answer.
12. A follow-up, "and if I send 80,000?", uses the words of the earlier turn and answers
    `not_available`, `over_cap`.
13. A turn that would pass its limits ends with a typed outcome. It never hangs.
14. The door is unreachable: one `failed` line with a reason code.
15. Every unit test runs with a scripted model and a fake door. None needs Ollama.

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
  bound the turn ends with a typed outcome.
- **FR-R-17** The host reaches every tool through the door, over MCP, with its own token. There is
  no in-process shortcut to the facts or the knowledge service.
- **FR-R-18** One short profile per channel, a versioned file. It changes only with a registered run.
- **FR-R-19** Before a lookup: every naming word of a string argument must appear in the customer's
  messages in this conversation, and a number must equal one the customer wrote. An argument that
  fails is dropped and the call goes ahead without it.
- **FR-R-20** A block is built by code from a tool result of this turn and from nothing else. Its
  `text` is what the customer reads and hears in the first iteration, so it is written for the app
  as it stands: plain lines, `**bold**` at most, and figures in the forms the app's speech reads.
- **FR-R-21** Before the reply: prose holding a currency amount or a percentage is dropped; and
  every figure in the outgoing answer must match a `figures` entry of this turn's results, or the
  turn fails closed.
- **FR-R-22** Only `user` messages are trusted as the customer's words. No figure is taken from
  the conversation's history.
- **FR-R-23** Both memory arrangements are implemented behind a setting and measured: the host
  keeping tool results between turns, and the host keeping nothing.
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

- **M1b:** scenarios 1 to 6 pass, and every call in `fee-lookups.json` gives the same result through
  MCP as through the plain API. Fails if the door changes a figure or holds a rule.
- **M2a:** scenarios 7 to 15 pass; a registered run on the fresh fee, conversation, messy-English
  and adversarial sets passes Gates 1 and 2. Fails if a currency amount or percentage appears in
  model prose in any transcript.
- **M2c:** scenarios 16 to 18 pass; a registered run on the full set of about 270 questions and the
  two-part set passes Gate 1, with explanations no worse than the current stack on the prose
  questions. Fails if the old generator is still on the answer path.

## Open — a decision is needed, not a guess

1. **The memory arrangement**, after M2a's run.
2. **Whether a turn always makes a second model call**, after M2c's run.

**Settled on 2 December 2026, by the user.** `main` is the release line. Staff content is a shell
for now. The first iteration answers through the app's existing customer-care pipeline, as text.
"Other mobile wallet" is every mobile money wallet in Kenya. Gate 2 is the relative pass mark stated
under *Done means*.
