# Tasks — `local-assembled-rag` · assistant platform

**The steps.** [spec.md](spec.md) says what; [plan.md](plan.md) says how.

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02 · Phases 0 and 1 done and merged · Phase 2: R-020 to R-033 done at `33037d8` on `platform/m1b-tool-door`, verified by the coordinator on 2026-12-02; R-032 run on the real services the same day, 41 of 41 identical, so **M1b is met**; not pushed and no pull request, both on the user's word; R-034 added the same day, to be done on this branch before the pull request, by the user's ruling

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

**No saved record of the 41 answers.** The user's ruling of 2 December 2026, on the session's
question. `make compare-tools` is the record: it is run again whenever it is wanted, and the
oracle is in the backend's repository. A saved file of answers would be a second copy of the
tariff to keep in step.

## Phase 3 — R3, the host · M2a

- [ ] **R-040** Branch `platform/m2a-host`. Skeleton, `make assistant` on loopback 8003.
- [ ] **R-041** **First:** tests for spec scenarios 7 to 15, on a scripted model and a fake door.
  See them fail.
- [ ] **R-042** `model.py`: Ollama chat with tools; temperature, seed and context length from
  settings and reported in `/health`.
- [ ] **R-043** [P] `door.py`: the MCP client, the host's own token, context in `_meta`. The host
  fetches the token itself, with the secret in the request body, and sends it as a header. It
  does not use the SDK's client-credentials provider (plan.md, "The door"). FR-R-17
- [ ] **R-044** [P] `hooks.py`, words-said, with unit tests: re-ordered words, "3k", "KES 3,000",
  an invented account type, an invented amount. FR-R-19
- [ ] **R-045** [P] `blocks.py` and `render.py`: the four frozen block types and their text; no
  template composes a figure or omits a condition. FR-R-20
- [ ] **R-046** `hooks.py`, the reply side: the prose scan and the receipts check. FR-R-21
- [ ] **R-047** `loop.py`: the bounds, the short-circuit, the outcome. FR-R-16
- [ ] **R-048** `memory.py`: both arrangements behind a setting. FR-R-22, FR-R-23
- [ ] **R-049** `api.py`: the NDJSON events, in the contract's order. FR-R-15
- [ ] **R-050** [P] `profiles/customer-app.md` and `skills/fees/`. FR-R-18, FR-R-24
- [ ] **R-051** [P] The structural test and the log test. The log test captures every logger in
  the process at DEBUG, not only the host's own: the SDK's client logs each message it sends,
  arguments included, and `httpx2` logs each request's URL (plan.md, "The door"). FR-R-25, FR-R-26
- [ ] **R-052** Reproduce `known_failures_tools.json`. Not scored; reported.
- [ ] **R-053** `eval/M2A_DESIGN.md`, committed before the run: the arms — memory A, memory B, and
  today's `/query` as baseline; the four sets; the gates; the scorer.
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
