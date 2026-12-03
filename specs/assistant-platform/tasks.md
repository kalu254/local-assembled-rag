# Tasks — `local-assembled-rag` · assistant platform

**The steps.** [spec.md](spec.md) says what; [plan.md](plan.md) says how.

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02 · Phases 0 and 1 done and merged · Phase 2: R-020 to R-034 done at `7dbd295` on `platform/m1b-tool-door`, verified by the coordinator on 2026-12-02; R-032 run on the real services the same day, 41 of 41 identical, so **M1b is met**; pushed by the session on the user's word to it, and merged by the user at 20:38 on 2026-12-02 (PR #2, `main` at `2db2bc5`: the same files as the verified `7dbd295`) · Phase 3 handed over on 2026-12-02, on the user's word: R-040 to R-052, to the build checkpoint; the user's three rulings on the run are in · the build checkpoint reported at `f65e1b5` on `platform/m2a-host`, and verified by the coordinator the same day: **built as reported, and not ready for the run** (see "M2a-build, as verified" under Phase 3); `make check-assistant` passes on the real services and R-052 has run, 12 of its 37 turns failing; not pushed · the user's five rulings on the checkpoint are in, and R-055 to R-065 follow from them, to **Checkpoint M2a-ready**; they are handed over when the user says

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

- [ ] **R-053** `eval/M2A_DESIGN.md`, committed before the run, after Checkpoint M2a-ready and
  after the wording is approved: the arms — memory A, memory B, and today's `/query` as baseline
  on both builds; the four sets; the gates; the scorer as ruling 6 has it, how the baseline's
  answers are held to the same rule, and the price words the scorer flags.
- [ ] **R-054** The run, once. Outputs and judgements under `eval/results/`.

**Checkpoint M2a.** Report per arm: wrong figures; answerable questions answered, against the
baseline; model calls, tokens and seconds a turn; every transcript in which a hook fired. **Fails
if** a currency amount or percentage appears in model prose in any transcript. Stop.

## Phase 4 — R4, knowledge · M2c

- [ ] **R-060** Branch `platform/m2c-knowledge`. **First:** tests for spec scenarios 16 to 18.
- [ ] **R-061** `POST /search` in `apps/rag`: retrieval, floor, entity check, audience. FR-R-27
- [ ] **R-062** The audience field: the column, `customer` by default at ingest, the filter in
  `/search`, and a test passage tagged `staff` that a `customer` request never receives. Tag
  nothing in the corpus: staff content is a shell in this iteration. FR-R-28
- [ ] **R-063** [P] `query_entities` and `missing_entities` out of the log; counts stay. FR-R-30
- [ ] **R-064** [P] `intake/figure_lint.py` and its report. FR-R-29
- [ ] **R-065** `search_knowledge` in the door; the explaining skill in the host. FR-R-31
- [ ] **R-066** `eval/M2C_DESIGN.md`, committed first: the short-circuit against "always ask
  again"; the two-part set and the full set.
- [ ] **R-067** The run, once.

**Checkpoint M2c.** Report as at M2a, plus explanations against the current stack on the prose
questions. **Fails if** the old generator is still on the answer path. Stop.

## Phases 5 to 7 — outline

Detailed when M2a has passed and the contract's §3.2 and §7 are frozen.

- [ ] **R-080** M3: the loan tools in the door; the loan skill and its checklist; the three loan
  blocks; the scripted conversation of the review's §7 as a registered run. FR-R-33, FR-R-34
- [ ] **R-090** M4: a second profile; a scripted outside client. FR-R-35
- [ ] **R-095** M5: the capacity run. FR-R-36
