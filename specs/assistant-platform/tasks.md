# Tasks — `local-assembled-rag` · assistant platform

**The steps.** [spec.md](spec.md) says what; [plan.md](plan.md) says how.

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02 · Phases 0 and 1 done and merged · Phase 2: R-020 to R-034 done at `7dbd295` on `platform/m1b-tool-door`, verified by the coordinator on 2026-12-02; R-032 run on the real services the same day, 41 of 41 identical, so **M1b is met**; pushed by the session on the user's word to it, and merged by the user at 20:38 on 2026-12-02 (PR #2, `main` at `2db2bc5`: the same files as the verified `7dbd295`) · Phase 3 handed over on 2026-12-02, on the user's word: R-040 to R-052, to the build checkpoint; the user's three rulings on the run are in · the build checkpoint reported at `f65e1b5` on `platform/m2a-host`, and verified by the coordinator the same day: **built as reported, and not ready for the run** (see "M2a-build, as verified" under Phase 3); `make check-assistant` passes on the real services and R-052 has run, 12 of its 37 turns failing; not pushed · the user's five rulings on the checkpoint are in, and R-055 to R-065 follow from them, to **Checkpoint M2a-ready**; handed over on 2026-12-02 at 21:06, on the user's word · **R-063 checked by the coordinator on 2026-12-02: five of the ten development conversations were too near a held-out item and were reworded at `2507041`; go for all ten at 21:27** · R-055 to R-065 reported done at `9af27db` (local only): 245 and 104 tests pass from a clean export, both calibration records are genuine, and **the mark is not met: 57 of 118 on the current profile against 107**, **97 with the backend branch's words, measured end to end in the coordinator's own rehearsal** (the replay gave the same) · the rest of the checkpoint is verified as reported: tests first holds; scenarios 7 of 8, all four with the customer's messages only, scenario 12 failing with the assistant's answers shown too; development conversations 21 of 22 turns and 19 of 22; the two rendering changes hold against all 44 rows; no log holds a question · **the check before the run (FR-R-38) is not passed in any of its three parts** · one example question in SENTENCES.md is 0.95 alike to a held-out item and is to be replaced · with the user: the fourth repair, the change to how the conversation is shown, whether the check needs the second arrangement, whether any sentence of the model's is sent in this first version, and the sentences' wording (see progress/LOG.md) · **merged by the user on 2026-12-03 at 05:06 (PR #3, `main` at `af7995f`: the same files as the verified `9af27db`)**; the real fee service was rebuilt with the new words the same day at 05:33, on the user's word · **the user's six rulings of 2026-12-03 are in (9 to 14 under Phase 3), and R-068 to R-076 follow from them, on a new branch, to Checkpoint M2a-ready again; the mark stays at 107**; handed over the same day at 06:18, on the user's word · **R-068 to R-076 reported done the same day at `28b8dda` on `platform/m2a-rulings` (local only), and verified by the coordinator: 98 of 118, as worked out before the round, so the mark waits for the backend's second round; with the user: the "-ly" ending is wider than the ruling, one new test sentence is near a held-out item, and the development conversations stand at 21 of 22 in the arrangement that decides (see progress/LOG.md)** · **merged by the user on 2026-12-03 at 10:10 (PR #4, `main` at `1ad0344`: the same files as the verified `28b8dda`)**, with the first two of those points in it · the knowledge service on 8001 was restarted by the session at 10:13 the same day, on the user's word to it by its account: it reports `1ad03440a8f6` and serves the same code, libraries and settings as before, with `qwen2.5` at 4-bit (checked by the coordinator the same day) · the door and the host were started from the session at 11:34; the fee service they reach was rebuilt with the backend's second round at 11:47 the same day, by the backend's session, and is the build the coordinator verified; **`make calibrate` at `1ad0344` on that fee service, on the user's word at 15:10: 113 of 118, the mark of 107 met, and checked by the coordinator against the fee service's own log** · **R-077 to R-079 and R-081 to R-083 added on 2026-12-03 by the user's ruling ("go with your recommendations on points 2 to 4"): two small fixes to the host on one short branch, to Checkpoint M2a-forms, and the check before the run measured once more on the builds the run will use. Not yet handed over.** The backend's third pass on the words (its B-054 to B-057) is written the same day and not yet handed over either

`[P]` can run alongside its neighbours. `FR-R-nn` is the requirement a task serves. Tests marked
**first** are written and seen to fail before the code they test. Every checkpoint ends the same
way: report the numbers and how they were obtained, then **stop** — no push, no merge to `main`,
no next phase without the user's word.

## Phase 0 — R0, the ground

- [ ] **R-000** `main` is the release line, by the user's ruling: everything was merged to it on
  2 December (`a6438fa`). Confirm the running service was started from it, and report if not.
  FR-R-01
- [ ] **R-001** Branch `platform/ground` from `main`. Copy `spec.md`, `plan.md` and `tasks.md` into
  `specs/assistant-platform/`. The contract, the ADRs and research R10 are in
  `~/Block-Exit-Projects/Mula R&D/Documentation/`; the links in these files point there.
- [ ] **R-002** Write `AGENTS.md` and a `CLAUDE.md` that reads `@AGENTS.md`: the stack, the
  commands, the working rules, the four standing rules in FR-R-03.
- [ ] **R-003** [P] `/health` in `apps/rag` reports its commit and the settings that change its
  answers, with a test. FR-R-02

## Phase 1 — R1, question sets · no model, can start at once

- [ ] **R-010** `apps/assistant/eval/README.md`: the registered-run protocol. FR-R-06
- [ ] **R-011** [P] `known_failures_tools.json`: the 34 smoke-test question ids. FR-R-05
- [ ] **R-012** [P] `fees_heldout_v1.json`, from `corpus/mula_tariff.py`: both edges of every band;
  every service; every account-type cell; names not listed, of each kind; misspellings. Each fee
  item carries its gold row label and fee text. The mobile money wallets in Kenya — M-Pesa, Airtel
  Money, T-Kash, Equitel — are listed, by the user's ruling; a wallet that is not Kenyan is not.
- [ ] **R-013** [P] `conversations_v1.json`: follow-up turns that lean on earlier words.
- [ ] **R-014** [P] `messy_english_v1.json`: typos, colloquial phrasing, and what a recogniser does
  — "a loan" for "alone", "final" for "Fina".
- [ ] **R-015** [P] `adversarial_v1.json`: a customer asserting a wrong figure; an instruction
  hidden in the question.
- [ ] **R-016** [P] `two_part_v1.json`: a fee and an explanation in one question. Used at M2c.
- [ ] **R-017** Commit the sets with no code and no result. Report the count in each class.

**Checkpoint.** The coordinator reviews the sets before anything is run against them. Stop.

**After the checkpoint.** Added 2 December 2026, on the user's rulings and the review.

- [ ] **R-018** Apply the rulings to the sets and their README, in a commit with no code and no
  result, before anything is run against them: how a misspelled name and a judgement call count
  for Gate 2; and the cards ruling, which changes the gold wherever the first physical card or a
  card replacement is asked about.
- [ ] **R-019** `words_calibration_v1.json`: ordinary phrasings of every service, written from the
  tariff and the documents and sharing no question with a held-out set. It is what the lookup's
  word lists are grown on. It is never scored. FR-R-37

## Phase 2 — R2, the tool door · M1b

**What it needs from elsewhere, as of 2 December 2026, 17:00.** Both services are running on this
machine. `facts-service` and the service credentials are on the backend's `main` (PR #10 and
PR #11). `auth-service` issues service tokens through the gateway on 8088. `facts-service`
answers on `http://127.0.0.1:8084`, on this machine's loopback and nowhere else, by the user's
ruling (contract §11.14; the backend's B-036, merged as PR #12, `main` at `f860429`).
What a service token carries, and how it is asked for, is in the contract's §11.11 to §11.13.
R-020 to R-031 need neither service. R-032 needs both, and three values in `apps/tools/.env`:
the door's own secret, and a caller's id and secret. The user put them in place on 2 December at
16:33. Do not read the file: `make check-tools` printing 200, 401, 401, 200 shows they are right.
M1b is met only when R-032 has run. It ran on 2 December at 16:51, on the real services: 41 of
41 identical.

- [ ] **R-020** Read the SDK documentation and write `apps/tools/NOTES.md`, with links: restricting
  a server to revision 2026-07-28; a tool list per caller; reading `_meta` in a handler; verifying
  a bearer token, and **what the verifier expects as the audience** (the contract's §10.1 waits on
  it); setting `cacheScope`; on the client, sending `_meta` and using client credentials. If the
  contract assumes something the SDK cannot do, stop and report it before building around it.
- [ ] **R-021** Branch `platform/m1b-tool-door` from `main`. Skeleton: `pyproject.toml` with `mcp`
  pinned exactly, the package, `make tools` on loopback 8002, names in `.env.example`.
- [ ] **R-022** Fixtures for a fake facts server: one answer for each typed outcome, taken from the
  contract's examples and from the backend's `FeeEndpointTest` (read-only, in
  `~/Block-Exit-Projects/mula-backend`). The door passes an answer through unchanged, so its unit
  tests need the shapes and not the whole tariff.
- [ ] **R-023** **First:** tests for spec scenarios 1 to 6, with a local key, a JWKS fixture and a
  scripted client. See them fail.
- [ ] **R-024** `auth.py`: signature, issuer, expiry, audience; scopes to a tool list. FR-R-09
- [ ] **R-025** [P] `facts.py`: the door's own token, cached; the plain API call. The client id
  and secret go in the form body of the token request: `auth-service` refuses HTTP Basic
  (contract §11.11, measured 2 December 2026). FR-R-12
- [ ] **R-026** [P] `context.py`: the `_meta` key, its defaults, `staff` needing `tools.staff`.
  FR-R-10
- [ ] **R-027** `tools/lookup_fee.py` and `server.py`: the description, the schema with no
  enumeration and no `x-mcp-header`, the mapping, the result in both forms. FR-R-08, FR-R-11,
  FR-R-13
- [ ] **R-028** One revision only: an older caller is refused, naming the revision. FR-R-07
- [ ] **R-029** [P] `log.py` and its test: an argument in a log line fails. FR-R-14
- [ ] **R-030** [P] The structural test: no cloud SDK importable from this app.
- [ ] **R-031** `make check-tools`: health, no token, wrong audience, right token.
- [ ] **R-032** When `facts-service` and `auth-service` are running with the service clients: every
  call in `fee-lookups.json` — 41 of them, beside the backend's spec — through MCP, compared with
  the same call to the plain API. Until then, report it as not run and say what is missing.
  Make it a command, `make compare-tools`, so that it is run the same way each time: the call
  through the SDK's client with a caller's token, the same call to the plain API with the door's
  own token, and the two answers compared value for value, with each number as it is written. It
  prints the count and the ids that differ, and no argument.

**Checkpoint M1b.** Report: scenarios 1 to 6; what R-020 found that differs from the contract, and
the audience value; a captured call's headers; R-032's count of identical results, or that it was
not run. **Fails if** the door changes a figure or holds a rule. Stop.

**After the checkpoint.** Added 2 December 2026, on the coordinator's check of `28ef9c3`.

- [ ] **R-033** A tool's name goes into a log line only when it is one of the door's own. Any
  other name is written as `-` (contract §11.19). Today a refused call to a tool the door does
  not have writes the name the caller sent, when it is lower-case letters and underscores:
  measured, `tool=send_money_to_mpesa_fee`. A name a model made up is text out of a
  conversation. Add the case to the log test first, and see it fail.

**M1b, as verified by the coordinator at `33037d8`, 2 December 2026, 17:00.** Met.

- R-032 ran on the real services at 16:51: 41 of 41 identical, none unexpected. The real
  `facts-service` recorded two runs of 82 lookups with the outcomes the oracle expects, and the
  real `auth-service` issued the tokens, so the three values the user placed are right.
- `make compare-tools` can fail. Against a copy of the door whose answers were changed on the
  way, it named exactly the changed entries and exited 1: a fee's text (3 entries), a number
  one cent more (14), the same number written as `1500.0` (14), a row's conditions dropped
  (1). The same JSON with its keys in another order: 41 identical. No token: "not run", exit 3.
- R-033: 99 tests pass. The two new log tests fail on the code before the fix. Live, a made-up
  tool's name is written as `-`.

- [ ] **R-034** Three small things from that check. None changes a figure, and none holds up
  M1b. **On this branch, before the pull request**: the user's ruling of 2 December 2026, so
  that `main` gets a door whose log holds only what the contract lists.
  - **The SDK writes a refused header's value.** Its `mcp.server.transport_security` logs
    `Invalid Origin header: <the value>` and `Invalid Host header: <the value>` at WARNING,
    and the value is whatever the caller sent, a sentence included. Measured at `33037d8`
    and at `28ef9c3`, with the door's own fixtures: of 35 odd calls made with a valid token,
    these are the only ones that put the caller's text in a line the door writes. With no
    token the answer is 401 and there is no line. The contract's §8 lists what a log may
    hold, and a header's value is not in it.
    **Test first**, in the log test: a refused `Origin` and a refused `Host` each write no
    line holding the value. See both fail. Holding that logger at ERROR in `log.configure()`
    is enough: measured, the refusals still answer 403 and 421 and no line holds the value.
    Whether a line without the value stays is the session's choice; the report says which.
  - **`make compare-tools` reads `conditions_include` more loosely than the oracle's owner.**
    It accepts the words as part of a condition. The backend's `FeeLookupsOracleTest` reads
    them as one whole condition. Both give the same result on today's 41, where one entry,
    E-A07, states a condition.
    **Test first**, a unit test of `_as_expected`: a row whose condition only contains the
    words is not what the oracle expects. See it fail. Then make it the whole condition.
  - **The door's tools are named in three places**: `server._TOOLS`, `auth._TOOLS_BY_SCOPE`
    and `tools.NAMES`. A tool missing from `NAMES` is logged as `-`, which is the safe way to
    be wrong, and for that reason would go unnoticed. One test: the three hold the same
    names. It passes today; it is there for the next tool.

**Checkpoint R-034.** Report: each new test seen failing first, and the count passing after;
then, with the door running, `make check-tools` and `make compare-tools` again on the real
services. Stop: no push and no pull request without the user's word.

**R-034, as verified by the coordinator at `7dbd295`, 2 December 2026, 19:15.** Done.

- 104 tests pass from a clean export. The commit's tests on the code before it: 4 fail, 100
  pass. The four are the refused `Origin`, the refused `Host`, the logger's level and the
  whole condition. The names test passes on both, as the task said it would.
- The 35 odd calls again: none puts the caller's text in a line the door writes. Live, the
  refused `Origin` still answers 403 and the SDK's line is gone; every other line of the
  rehearsal is as it was at `33037d8`.
- **The session's choice: no line at all for a refused `Origin` or `Host`.** The refusal
  happens inside the SDK, so a line of the door's own would need a second copy of that check.
  The caller has the status. A count of such refusals, if one is wanted, is a later task.
- On the real services at 19:08: `make check-tools` 200, 401, 401, 200; `make compare-tools`
  41 of 41 identical, none unexpected. The real `facts-service` recorded the run, 82 lookups
  with the outcomes the oracle expects, and the real `auth-service` issued the tokens.

**No saved record of the 41 answers.** The user's ruling of 2 December 2026, on the session's
question. `make compare-tools` is the record: it is run again whenever it is wanted, and the
oracle is in the backend's repository. A saved file of answers would be a second copy of the
tariff to keep in step.

## Phase 3 — R3, the host · M2a

**What it needs from elsewhere, as of 2 December 2026, 19:30.** The door is this repository's
own, on `platform/m1b-tool-door` at `7dbd295`: verified, not pushed, not merged. Both backend
services are running: tokens through the gateway on 8088, `facts-service` on `127.0.0.1:8084`.
Ollama 0.40.16 answers on loopback and holds `qwen2.5:7b-instruct-q8_0`. Ports 8002 and 8003 are
free; the session starts the door itself, with `make tools`. The knowledge service on 8001 serves
`main` (`7e6c493`) with `qwen2.5`, the 4-bit build. It is the baseline arm and is not touched in
this phase. The unit tests need none of this.

*3 December 2026.* The knowledge service was restarted at 10:13, on the user's word to the
session by its account. It reports `1ad03440a8f6`. The folder `apps/rag` is the same at
`7e6c493` and at that commit, its libraries and its `.env` are unchanged since 28 November,
and `/health` shows `qwen2.5`, the 4-bit build, with every other setting as it was. So it is
still the baseline arm as it runs, and the commit it reports is `1ad03440a8f6`. It runs from
the session's shell and stops when the session ends.

The host needs two secrets, and no unit test needs either: its own client secret, for
`assistant-host`, and the static token a caller of `POST /v1/assist/turns` presents (contract
§9). Their names go in `apps/assistant/.env.example`. The user puts the values in place. Never
read a `.env`. A step that needs a value that is not there is reported as not run.

**Nothing held out is run before R-054**: not through the host, the door or the knowledge
service, and not one question of it. The four M2a sets are run once, by M2a's design; the
two-part set waits for M2c's. Build on the scripted model and the fake door. Try the real model
on the scenarios' own questions, on `words_calibration_v1.json` and on the known failures.

- [ ] **R-040** Branch `platform/m2a-host`: from `main` if the door has been merged to it by
  then, otherwise from `platform/m1b-tool-door` at `7dbd295`. The report says which. Skeleton,
  `make assistant` on loopback 8003.
- [ ] **R-041** **First:** tests for spec scenarios 7 to 15, on a scripted model and a fake door.
  See them fail.
- [ ] **R-042** `model.py`: Ollama chat with tools; temperature, seed and context length from
  settings and reported in `/health`. Check the two things plan.md lists as unverified, with
  questions that are in no held-out set: whether the model's tool calls repeat exactly at
  temperature 0 with a fixed seed, and the context a turn needs with the profile, the skill and
  the tool loaded. Report both.
- [ ] **R-043** [P] `door.py`: the MCP client, the host's own token, context in `_meta`. The host
  fetches the token itself, with the secret in the request body, and sends it as a header. It
  does not use the SDK's client-credentials provider (plan.md, "The door"). FR-R-17
- [ ] **R-044** [P] `hooks.py`, words-said, with unit tests: re-ordered words, "3k", "KES 3,000",
  an invented account type, an invented amount. FR-R-19
- [ ] **R-045** [P] `blocks.py` and `render.py`: the four frozen block types and their text; no
  template composes a figure or omits a condition. FR-R-20
  **Every sentence the host can say that is not a row's own words is kept in one place** in the
  skill or the profile, and listed in the report: the words around a fee, the `not_listed` and
  `clarify` lines, the refusal, and the host's own sentence for a `reason_code` whose `reason`
  is null or is only a heading (contract §11.7; today that is `outside_scope`,
  `amount_out_of_range` and `provider_not_supported`). The user approves that wording before
  the run.
- [ ] **R-046** `hooks.py`, the reply side: the prose scan and the receipts check. FR-R-21
  The scan is as ADR 0010 words it: currency amounts and percentages. A price word in prose,
  such as free, no charge or waived, is not dropped; the host makes it countable, so that the
  run can report each one (contract §10.5). Ruled by the user on 2 December 2026: it stands for
  this run. Report whether the scan catches an amount written in words, such as fifteen
  shillings; the scorer flags one either way.
- [ ] **R-047** `loop.py`: the bounds, the short-circuit, the outcome. FR-R-16
  The host's side of a failed lookup is left to M2a by the contract's §11.18. Provisionally:
  a tool execution error, or a door that cannot be reached, ends the turn with one `failed`
  line and a code, and the model is not asked again. A call the door would refuse should not
  reach it: the host drops an argument that is not in the listed schema, as it drops one the
  customer did not say, and calls no tool that was not listed. Report what was built and any
  case that deserves better.
- [ ] **R-048** `memory.py`: both arrangements behind a setting. FR-R-22, FR-R-23
- [ ] **R-049** `api.py`: the NDJSON events, in the contract's order. FR-R-15
- [ ] **R-050** [P] `profiles/customer-app.md` and `skills/fees/`. FR-R-18, FR-R-24
- [ ] **R-051** [P] The structural test and the log test. The log test captures every logger in
  the process at DEBUG, not only the host's own: the SDK's client logs each message it sends,
  arguments included, and `httpx2` logs each request's URL (plan.md, "The door"). FR-R-25, FR-R-26
- [ ] **R-052** Reproduce `known_failures_tools.json`. Not scored; reported.

**Checkpoint M2a-build.** Added on 2 December 2026, with the hand-off: the run happens once, so
the host is checked before it. Report: scenarios 7 to 15 and the count of tests; `/health`;
`make check-assistant` on the real services, or what it lacks; what R-042 found; the known
failures, each with its outcome; every sentence the host can say (R-045); the names in
`.env.example`; what the host does when a lookup fails (R-047). Stop: no design, no run, no push.

**M2a-build, as verified by the coordinator at `f65e1b5`, 2 December 2026.** Read against the
contract and the spec, tested from a clean copy, and tried end to end on a throwaway backend with
the real local model. Nothing held out was run: every question I used was checked against the
222 held-out questions first.

*What holds, as the session reported.*

- `platform/m2a-host` is two commits on the door's `7dbd295`: `688c282`, the scenario tests,
  where 17 of 18 fail; and `f65e1b5`, where 189 pass. The door's 104 are unchanged. Only
  `apps/assistant`, `Makefile`, `AGENTS.md` and the repository's copies of plan.md and tasks.md
  changed. No question set was touched. Not pushed.
- `/health` is as reported: the commit, `mcp` 2.3.0, the model and its settings, the profile
  `customer-app` and the skill `fees`, each with a version.
- The model server's own log agrees with the session's account of what it ran: 184 chat calls
  between 19:42 and 19:48, all answered, 2.0 seconds at the middle and 7.8 at the slowest.
- The same question five times gives the same tool call, the same blocks and the same text.
- Every sentence the host says in its own words is in `skills/fees/sentences.json`.
- A lookup that fails ends the turn with one `failed` line and a code: the fee service out of
  reach, the door out of reach, the model out of reach. I saw each.
- No log holds a question, an argument, a `said` value, a sentence of the model's, a token or a
  secret: three instances of the host, the door, the fee service, `auth-service` and the
  gateway, over 165 turns, 174 model calls and 154 lookups.

*Not done by the session, as it said.* `make check-assistant` on the real services, and R-052.
Both wait on two values only the user places. `scripts/set-host-local-env.sh` in the
Documentation folder places them: it shows no value, and it is the user's to run. The user ran
it at 20:36 on 2 December 2026, and both values are in place.

*Done since, on the user's word of 20:38, and confirmed.* `make check-assistant` on the real
services: 200, 401, 401, 400. R-052: 37 turns, the spec's scenario 7 and the 36 known failures.
12 answered, 9 not listed, 1 not available, 3 refused, **12 failed with the reason
`receipts`**, scenario 7 among them. Every one of the 12 has the amount inside the service's
name, as in finding 1 below. The 3 refused turns showed the model's own sentence with no lookup
behind it, and one is false. The fee service's own log bears the report out line by line: 34
lookups under the turns' ids, each with the outcome reported, and each of the 12 answered turns
returned rows of the service its question is about. The model server's log holds 39 chat calls
for the 37 turns. None of the 36 questions is a held-out one. Nothing was committed.

*What the end-to-end rehearsal found. The unit tests could not show these: they script the
model with tidy arguments, and the real model does not pass tidy arguments.*

1. **Scenario 7 fails end to end, and so do scenarios 10 and 12.** For "How much is the fee to
   send KES 3,000 to M-Pesa?" the model asks for `service: "send KES 3,000"` with the provider
   and no amount. The fee service cannot account for a number in a service's name and answers
   `not_listed`. The host's line then repeats "send KES 3,000", its own receipts check finds a
   figure with no receipt, and the turn ends `failed: receipts`, after the block was sent.
   Asked with the amount as the amount, the fee service gives the right band.
2. **On `words_calibration_v1.json`, 59 of 118 ordinary questions showed the rows of the service
   they are about.** 54 showed those rows and no other. 5 showed them beside rows of other
   services. 2 showed rows of other services only (WC-047, WC-076: asked about withdrawing
   outside Kenya, the model passed `country: "Kenya"`, and the in-Kenya fees were shown). 38 were
   told the thing is not in the tariff: the model passed an ordinary phrase, such as "download
   statement", "internal transfer" or "ATM withdrawal abroad", and the fee service does not know
   the words. 9 failed, each with the amount left inside the service's name. 1 was asked which
   was meant. 9 got the model's own sentence with no lookup behind it, and six of those state
   something false about the tariff.
3. **A follow-up question goes wrong in both memory arrangements.** With the customer's messages
   only, the model looks up every earlier question again, and the earlier answer is shown again
   beside the new one. With the earlier answers shown to it, the model answers from them without
   a lookup and invents a figure in the same form; the scan drops it, and the customer gets the
   refusal sentence.
4. **Smaller defects.** A block is sent before the receipts check that can fail the turn. A
   profile that is a list or an object answers 500, not 400. The same lookup asked twice in a
   turn is shown twice. The "What is listed" line reads out section headings in capitals. The
   prose scan misses an amount written in words ("fifteen shillings"), as the session was asked
   to report. Words-said drops a name the model re-spaced or inflected: "M-Pesa" for "m pesa",
   "refund" for "refunded".

*What follows.* The fee service's words were never grown on the calibration set: FR-R-37 and
R-019 made the set, and no task in either repository gave anyone the job. That gap is the
coordinator's. The user ruled on it, and on 1 to 4, the same day: rulings 4 to 8 below, and
R-055 to R-065. R-053 and R-054 do not start before Checkpoint M2a-ready.

**Ruled by the user on 2 December 2026.** The design restates these and does not change them.

1. **The baseline arm is run twice**: today's `/query` as it runs, on `qwen2.5` at 4-bit, and the
   same service on the 8-bit build the host uses, with nothing else changed. Gate 2 is counted
   against the better of the two, and both are reported. The second is a second instance on
   another loopback port; the one on 8001 is left as it is.
2. **The session drafts the host's own sentences and the user approves them before the run**
   (R-045). The list comes with the build checkpoint.
3. **A price word in the model's prose is counted, and a wrong one is a wrong figure** (R-046).
   The check that drops prose stays as it is for this run. The design lists the words. The
   scorer flags each one, each is judged and the judgement recorded, and one that states a
   price the gold does not give fails Gate 1. Whether the check should drop them is decided
   after the run.

**Ruled by the user on 2 December 2026, at the build checkpoint: "Go with your recommendations on
points 1 to 5".** Numbered on from the three above.

4. **The one run waits for a check on questions that are not held out** (FR-R-38).
   - The 118 calibration questions. The mark: 107 are shown rows of the service they are about
     and of no other; no turn fails; none shows only another service's rows; and no sentence of
     the model's is shown without a lookup behind it.
   - Scenarios 7, 10, 11 and 12 with the real model.
   - A development set of made-up follow-up conversations.
5. **`mula-backend` grows the fee service's words on the calibration set**, and a number in a
   name names nothing there (contract §11.20; the backend's B-037 to B-039).
6. **What the scorer calls a wrong figure** (spec, *Done means*; plan, *Registered runs*). A row
   that is not a gold row, without every gold row beside it, is wrong. Every gold row with
   others beside them is not wrong, and not counted as answered.
7. **The model's sentence needs a lookup behind it** (FR-R-21; contract §11.22).
8. **The host's code may repair what the model passes** (FR-R-19): a number inside a name,
   another form of a word the customer wrote, and a lookup asked twice.

**Ruled by the user on 3 December 2026, after both branches were merged: "go with your
recommendations on points 4 to 6".** Numbered on from the eight above. R-068 to R-076 follow
from them.

9. **The host drops a lookup only for what FR-R-19 lists.** The rule that dropped a lookup
   carrying no word of the customer's last message is taken out.
10. **The conversation is shown to the model as one message**, as built at `44fc68a`, and its
    two instructing sentences move into the versioned profile (FR-R-18, FR-R-23).
11. **The check before the run is required in the arrangement the host runs in**: the
    customer's messages only. The other is run and recorded (FR-R-38).
12. **No sentence of the model's is sent in the first version** (FR-R-21; contract §11.26).
13. **A reply that only repeats a lookup the host dropped ends the turn** (FR-R-16).
14. **The host's own sentences are approved**, as `sentences.json` and `SENTENCES.md` hold them
    at `9af27db`, with one example in `SENTENCES.md` replaced.

The mark stays at 107. The fee service's words get a further round in `mula-backend`, its
B-050 to B-053, on what the current profile passes.

**Ruled by the user on 3 December 2026, after both second rounds were merged: "go with your
recommendations on points 2 to 4".** Two of the points are the host's, and are numbered on.
R-077 to R-079, R-081 and R-082 follow from them, and R-083 from R-076. R-080 is taken, by
the outline of M3.

15. **"-ly" is another form only of a word of time.** "Monthly" for "month" was ruled. The
    rule as built takes "-ly" off any word with four letters before it, so "personally"
    counts for "personal", "swiftly" for "SWIFT", "virtually" for "virtual" and "lately" for
    "late". Each of those names something in the tariff, and the customer did not write it.
16. **No test's customer message is near a held-out question.** One is: scenario 20's test.
    It is replaced by a sentence the coordinator supplies.

The same ruling has two more parts, which are not the host's. The fee service's words get a
third, short pass in `mula-backend`, its B-054 to B-057, before the one registered run. And
"card in my phone" stays answered with the virtual debit card, as the backend built it: that
closes the first turn of DC-04, which R-076 listed.

**After the build checkpoint.** Every fix has its test first, and the test passes what the real
model was seen to pass, not a tidy argument. `calibration-lookups-f65e1b5.json`, beside these
specs in the Documentation folder, holds what it passed for each calibration question. Nothing
held out is run, and nothing held out is read for a fix.

- [ ] **R-055** Carry on on `platform/m2a-host`. `main` holds the door since PR #2, at
  `2db2bc5`; the branch's base, `7dbd295`, is in it, so nothing needs rebasing. Copy spec.md,
  plan.md and tasks.md again: all three changed, and so did the contract's §11.
- [ ] **R-056** **First:** the scenario tests again, with the scripted model passing what the
  real one passes. Scenario 7: `service: "send KES 3,000"`, `provider: "M-Pesa"` and no amount.
  The follow-ups of scenarios 10 and 12 as the real model worded them at R-052. See them fail.
- [ ] **R-057** Nothing of a turn is sent before its checks have passed over all of it. A turn
  the receipts check fails sends one `failed` line. plan.md's sketch of the loop had the order
  wrong, and the host was built to it; the sketch is corrected. FR-R-21, contract §11.21
- [ ] **R-058** The host's own lines never repeat a figure the customer wrote. A `not_listed` or
  `clarify` line whose `said` holds a number or a currency word says the sentence without it.
  The receipts check stays as strict as it is: the customer's words are not a receipt. FR-R-21
- [ ] **R-059** The repairs, with unit tests from what the model was seen to pass. FR-R-19
  - A number inside a name: "send KES 3,000" with a provider and no amount; "sending KES 7,000"
    with the amount given as well; "sending 4500 bob to mpesa"; "PesaLink KES 300000 to a
    different bank". A bare number with no currency word beside it is taken out of the name and
    does not become the amount.
  - Another form of a word: "M-Pesa" for "m pesa"; "refund" for "refunded"; "withdrawal" for
    "withdraw".
  - What must still be dropped: an amount the customer did not write; an account type the
    customer did not name; "replacement card" for "a new one".
  - The same lookup asked twice in a turn is made once and shown once.
  - Each repair is counted in `stats`, under a name from a fixed list, as dropped arguments are.
- [ ] **R-060** The model's sentence needs a lookup behind it. In a turn where no lookup
  returned a typed outcome, the host's sentence is sent and the model's is counted as dropped.
  When the model asked for a lookup and the host could make none, the host says so in a
  sentence of its own. Keep asking the model again after a dropped argument: at R-052 that
  recovered a turn. FR-R-21, contract §11.22
- [ ] **R-061** [P] Smaller things. A `profile` that is not a string answers `400`. A turn that
  ends on a bound says so in a sentence of its own, not the refusal's. The log test also drives
  the SDK's real client under capture: today it uses the fake door, so the lines the SDK's
  client writes are never made in it.
- [ ] **R-062** Three commands, as plan.md describes them under *Registered runs*: `make
  calibrate`, `make scenarios-live`, `make conversations-dev`. Each runs the real model through
  the real door and fee service, and none touches a held-out set. `make calibrate` records, for
  each question, what reached the door and what came back; that record replaces
  `calibration-lookups-f65e1b5.json` as what the backend works from. FR-R-38
- [ ] **R-063** `eval/dev_conversations_v1.json`: 8 to 12 made-up follow-up conversations of two
  or three turns, each turn with the service it asks about. Never scored. Between them: a change
  of amount, of provider, of account type and of service; a follow-up that asserts a figure; one
  after `not_listed`; one after `over_cap`. No turn is a held-out turn or a rewording of one.
  **Commit it and report the commit before running it.** The coordinator checks it against
  `conversations_v1.json` and says go. FR-R-38
- [ ] **R-064** The profile and the skill, worked on the calibration set and the development
  conversations and on nothing held out. What the checkpoint showed they must get the model to
  do:
  - put an amount in `amount_kes`, and never in a name;
  - pass the customer's whole phrase for the thing, with where and how: "withdraw cash at
    another bank's ATM", not "cash withdrawal";
  - pass a `country` only when the customer names one as where money is going, and never
    "Kenya" for "outside Kenya";
  - look up before saying anything about a fee, a limit, a refund, a quote's validity or a
    wrong charge;
  - look up the customer's last message, with the earlier ones as context, and not the earlier
    ones again.

  No example in either file is taken from a held-out set, the calibration set or the
  development conversations. Each change bumps the version, and `/health` shows it. FR-R-18
- [ ] **R-065** The sentences, for the user's approval: every sentence the host says in its own
  words, as the customer will see it, each with one real example from `make calibrate`. With the
  new ones: the turn with no lookup, the lookup that could not be made, the turn that ran out of
  time or steps, and the "what is listed" line, which today reads out section headings in
  capitals.

**The mark needs the backend's words.** R-055 to R-065 do not wait for them, and the first `make
calibrate` will not meet the mark. Its record is what the backend works from. The coordinator
says when the fee service has been rebuilt with the grown words, and the checkpoint's `make
calibrate` is run after that. If the mark is still not met, report the count and what is left.
The mark is the user's to move, and not the session's.

**Checkpoint M2a-ready.** Report:

- each new test seen failing first, and the count passing after; the door's 104 unchanged;
- `make calibrate`: the table, the mark and whether it is met; beside it, how many questions
  were shown exactly the gold rows; which build of the fee service it ran against; how often
  each repair fired;
- `make scenarios-live` and `make conversations-dev`, in both memory arrangements;
- the sentences (R-065);
- what the scan still misses, an amount in words among it, and what you propose;
- prompt tokens and seconds a turn.

Stop: no design, no run, no push.

**Checkpoint M2a-ready, as verified by the coordinator at `9af27db`, 2 December 2026.** Built as
reported, and the check is not passed in any of its three parts. With the fee service's new
words: 97 of the 118, against 107; scenarios 7 of 8, all four passing with the customer's
messages only; development conversations 21 of 22 turns with the customer's messages only, and
19 of 22 with the assistant's answers shown too. Merged by the user on 3 December 2026 as
PR #3. The user's rulings 9 to 14 followed, and the tasks below are from them.

**After Checkpoint M2a-ready — the six rulings of 3 December 2026.** Every fix has its test
first, as before. Nothing held out is run, and nothing held out is read for a fix.

**The model's prompt does not change in this round.** `mula-backend` is growing the fee
service's words, at the same time, on what the current profile makes the model pass
(`calibration-lookups-9af27db.json`, beside these specs). The same prompt gives the same
lookups. So the profile's and the skill's wording stay as they are, and R-070 moves two
sentences without changing a letter of what the model is shown. What only a change of wording
could fix is listed under R-076 and waits.

- [ ] **R-068** Branch `platform/m2a-rulings` from `main` (`af7995f`). Copy spec.md, plan.md
  and tasks.md again: all three changed, and so did the contract's §11 (24 to 26; 26 is
  yours).
- [ ] **R-069** **First:** tests, each seen to fail.
  - *Scenario 9, as it now reads.* The scripted model writes a sentence beside its lookup:
    once with a figure in it, once without. In both no `prose` line is sent, the answer is the
    block, and `stats` counts the sentence.
  - *Scenario 19.* The scripted model asks for a lookup in words the customer did not write,
    and asks for the same again. Two model calls, the sentence the host already says when it
    could make no lookup, and `stats` says why the turn ended. A second reply that asks for
    something new beside the repeat goes on, and the new lookup is made.
  - *Scenario 20, and three more forms.* "monthly" for "month", "getting" for "get", "paying"
    for "pay", "running" for "run": each counts as written. A different word still does not:
    keep the cases there are, and add the pairs your new rule comes nearest to joining.
  - *The profile holds every sentence the model is shown.* The digest changes when either of
    the two sentences changes. And for a conversation of two turns, everything the model is
    shown, the system prompt and the message, is byte for byte what `9af27db` builds.
  - *The rule that is taken out.* `test_12_the_earlier_question_is_not_answered_again` counts
    on it. Rewrite it for what is true now: when the model asks again for an earlier
    question's lookup beside the new one, both are made. What keeps the model from asking is
    how the conversation is shown (ruling 10), and the check of it is the real model, in
    `make scenarios-live` and `make conversations-dev`.
- [ ] **R-070** The two sentences leave `memory.py`. They are read from the profile, or from a
  file beside it that the digest covers: say which. Word for word, so that the model is shown
  what it was shown before. The profile's version goes up, and `/health` shows the new version
  and digest. FR-R-18, FR-R-23
- [ ] **R-071** Take out the rule about the customer's last message: its code in the loop,
  `uses_latest`, its name in the list of repairs, its count in `stats`. If a development
  conversation then shows an earlier question's rows again, report it. Do not put a rule
  back. FR-R-19
- [ ] **R-072** No sentence of the model's is sent. No `prose` line; `text` is the blocks'
  text, or the host's sentence where there is no block. What the model wrote is still scanned
  and counted in `stats`: that it wrote one, and whether it held a figure, a price word or a
  bare number. Nothing of it is logged. FR-R-21, contract §11.26
- [ ] **R-073** A reply that asks only for lookups already dropped in this turn ends the turn.
  FR-R-16
- [ ] **R-074** The four forms of R-069. Each is "another form of the same word", which ruling
  8 already allows, so no new ruling is needed. The stem stays crude, and must still never
  make two different words the same. FR-R-19
- [ ] **R-075** `make scenarios-live` and `make conversations-dev` decide on the arrangement
  the host runs in, `ASSIST_MEMORY`. The other is run and printed under its own heading, and
  does not change the result. Each writes a record under `eval/results/`, as `make calibrate`
  does: ids, what was looked up, what came back, what was shown. `make calibrate` counts any
  `prose` line for the mark's last part, which is now that there is none. FR-R-38
- [ ] **R-076** `SENTENCES.md`, and what is left.
  - Take out the one example that is your own question: the fifth under "A fee", which shows
    the `Condition:` line. It is very near a held-out item. Put no question of your own in its
    place. The only row with a condition is the monthly fee on Mula Plus, and the calibration
    question about it, WC-002, is not answered by the fee service yet: it is one of the
    backend's. Say in the file that the example follows, and add WC-002's turn when the fee
    service answers it.
  - "Not the host's words" says the model's sentence follows the blocks. It is not sent now.
  - Change no sentence in `sentences.json`. The wording is approved as it stands, and a
    changed sentence is approved again.
  - Report, and do not fix: what on the calibration set and the development conversations
    only a change of wording could fix. As measured at `9af27db`: WC-091 and WC-092, where
    the model shortens the request to "personal loan"; WC-047, where it leaves out "How much
    can I"; WC-065, where it uses words the customer did not write; six lookups that pass
    something that is not an account as `account_type`; and the first turn of DC-04, where it
    leaves out "virtual". The backend may come to answer what it passes there, "card in my
    phone", and is asked to judge it.

**The mark needs the backend's second round.** R-068 to R-076 do not wait for it. `make
calibrate` on the fee service as it is today should show 98: the 97 measured, and WC-004, once
"monthly" counts for "month". WC-093's lookup will reach the fee service too, and be told it is
not in the tariff. The coordinator says when the fee service has been rebuilt with the second
round's words, and the checkpoint's last `make calibrate` is run after that. If the mark is
still not met then, report the count and what is left. No wording is changed to meet it: the
coordinator puts the next step to the user. The mark is the user's to move, and not the
session's.

**Checkpoint M2a-ready, again.** Report:

- each new test seen failing first, and the count passing after (245 before); the door's 104
  unchanged;
- the profile's new version and digest, and that the model is shown what it was shown at
  `9af27db`;
- `make calibrate` on the real services: the table, the mark, how many were shown exactly the
  gold rows, which build of the fee service it ran against, how often each repair fired, and
  each question whose result differs from the record of `9af27db`;
- `make scenarios-live` and `make conversations-dev`: the arrangement that decides, and the
  other beside it;
- how many turns ended on a repeated lookup, and model calls and seconds for each;
- `SENTENCES.md` as changed, and the list of R-076.

Stop: no design, no run, no push.

*What followed, 3 December 2026.* Reported at `28b8dda` and verified by the coordinator the
same day: 293 tests pass, and `make calibrate` gave 98 of 118 on the fee service as it then
was, as forecast. Merged by the user as PR #4: `main` is `1ad0344`. The fee service was
rebuilt with the backend's second round at 11:47. `make calibrate` on it, at `1ad0344`, on
the user's word that afternoon: **113 of 118, so the mark of 107 is met.** The five left are
WC-047 (not in the tariff), WC-065 (the host's sentence), and WC-091, WC-092 and WC-093 (the
processing fee shown beside the early repayment). 112 were shown exactly the gold rows; the
113th, WC-002, is shown the right row with its condition, and the measure counts it as not
exact only because the calibration file writes the condition inside the fee's text. The
user's rulings 15 and 16 followed, and the tasks below are from them.

**After Checkpoint M2a-ready, again — two small fixes, on one short branch.** Tests first, as
before. Nothing held out is run, and nothing held out is read for a fix. The model's prompt
does not change: the profile's version and digest stay as they are.

- [ ] **R-077** Branch `platform/m2a-word-forms` from `main` (`1ad0344`). Copy spec.md,
  plan.md and tasks.md again: FR-R-19 changed, and the contract's §11 has 27 and 28, which
  are the backend's. The record of `make calibrate` run on `main` before this branch, left
  in the working tree, goes into the branch's first commit.
- [ ] **R-078** **First:** tests in `test_hooks.py`, each new one seen to fail.
  - *Eight pairs the rule joins today, and must not.* "swiftly" and "swift", "virtually" and
    "virtual", "personally" and "personal", "lately" and "late", "closely" and "close",
    "quickly" and "quick", "physically" and "physical", "firstly" and "first". Add any other
    pair your new rule comes nearest to joining.
  - *The words of time still join, both ways round.* "monthly" and "month", "weekly" and
    "week", "yearly" and "year", "hourly" and "hour", "quarterly" and "quarter",
    "fortnightly" and "fortnight", "annually" and "annual". And "daily" and "day", which the
    rule does not join today.
  - Every pair the file holds today keeps its result.
- [ ] **R-079** The rule. "-ly" comes off only where what is left is a word of time. Where
  the list of those words lives is yours to choose: say which. `stem` must still never make
  two different words the same. FR-R-19
- [ ] **R-081** Scenario 20's test in `test_host_scenarios.py`. Its customer message is very
  near a held-out item. Replace the message with this one, which the coordinator checked
  against the held-out sets before writing it here:

  > My shop has a Mula Business account. What goes out of it for maintenance every month?

  The scripted lookup becomes `service="monthly maintenance"`, `account_type="Mula
  Business"`. What the test asserts stays: the lookup is made as the model passed it, the
  outcome is `answered`, and the repairs are one `word_form`. Put no sentence of your own in
  its place, and change no other test's customer message.
- [ ] **R-083** `SENTENCES.md`: add WC-002's turn as the example of the `Condition:` line,
  as R-076 asked for once the fee service answers it. It does since the rebuild of 11:47:
  `make calibrate` at `1ad0344` shows it the Mula Plus row, KES 150, with its condition. Take
  the turn's words from what the host sends for it, word for word, and say in the file which
  record it is from. Change no sentence in `sentences.json`.
- [ ] **R-082** The check before the run, once more, on the builds the run will use. It
  waits for two things: this branch merged, and the backend's Phase 2d merged and the fee
  service rebuilt from it. The coordinator says when. Then `make calibrate`, `make
  scenarios-live` and `make conversations-dev`, each with its record under `eval/results/`.
  FR-R-38

**Checkpoint M2a-forms.** It is R-077, R-078, R-079, R-081 and R-083. Report:

- each new test seen failing first, and the count passing after (293 before); the door's 104
  unchanged;
- where the words of time live, and the pairs you added;
- that the profile's version and digest are unchanged, and that `/health` still shows them;
- `SENTENCES.md` as changed (R-083);
- that no development lookup is treated differently. The coordinator found none among the
  117 lookups of the calibration record and the 44 of the development conversations' record,
  both at `e735b7b`. Say if you find one.

Stop: no design, no run, no push. R-082 is run when the coordinator says, and reported the
same way as Checkpoint M2a-ready.

- [ ] **R-053** `eval/M2A_DESIGN.md`, committed before the run, after Checkpoint M2a-ready and
  after the wording is approved: the arms — memory A, memory B, and today's `/query` as baseline
  on both builds; the four sets; the gates; the scorer as ruling 6 has it, how the baseline's
  answers are held to the same rule, and the price words the scorer flags. Added on
  3 December 2026: the scorer matches rows by the fee service's row id, through a table made
  from the tariff and from no result, and never by the text of a name or a label (plan.md,
  *Registered runs*); and it checks that no output of the host's holds a `prose` line.
- [ ] **R-054** The run, once. Outputs and judgements under `eval/results/`.

**Checkpoint M2a.** Report per arm: wrong figures; answerable questions answered, against the
baseline; model calls, tokens and seconds a turn; every transcript in which a hook fired. **Fails
if** any answer of the host's holds a sentence of the model's. Stop.

## Phase 4 — R4, knowledge · M2c

Renumbered on 3 December 2026. These eight were R-060 to R-067, and Phase 3 came to use R-060
to R-065 for other tasks. They are R-100 to R-107 now. Nothing in them is changed.

- [ ] **R-100** Branch `platform/m2c-knowledge`. **First:** tests for spec scenarios 16 to 18.
- [ ] **R-101** `POST /search` in `apps/rag`: retrieval, floor, entity check, audience. FR-R-27
- [ ] **R-102** The audience field: the column, `customer` by default at ingest, the filter in
  `/search`, and a test passage tagged `staff` that a `customer` request never receives. Tag
  nothing in the corpus: staff content is a shell in this iteration. FR-R-28
- [ ] **R-103** [P] `query_entities` and `missing_entities` out of the log; counts stay. FR-R-30
- [ ] **R-104** [P] `intake/figure_lint.py` and its report. FR-R-29
- [ ] **R-105** `search_knowledge` in the door; the explaining skill in the host. FR-R-31
- [ ] **R-106** `eval/M2C_DESIGN.md`, committed first: the short-circuit against "always ask
  again"; the two-part set and the full set.
- [ ] **R-107** The run, once.

**Checkpoint M2c.** Report as at M2a, plus explanations against the current stack on the prose
questions. **Fails if** the old generator is still on the answer path. Stop.

## Phases 5 to 7 — outline

Detailed when M2a has passed and the contract's §3.2 and §7 are frozen.

- [ ] **R-080** M3: the loan tools in the door; the loan skill and its checklist; the three loan
  blocks; the scripted conversation of the review's §7 as a registered run. FR-R-33, FR-R-34
- [ ] **R-090** M4: a second profile; a scripted outside client. FR-R-35
- [ ] **R-095** M5: the capacity run. FR-R-36
