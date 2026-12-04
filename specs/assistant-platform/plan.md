# Plan — `local-assembled-rag` · assistant platform

**How to build it.** What and why are in [spec.md](spec.md); the steps are in [tasks.md](tasks.md).

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02; that day's rulings are applied, and the six of 3 December 2026
**Read first:** ADR 0010, ADR 0011, [the contract](../../../assistant-platform-contract.md),
[research R10](../../../research/mcp-specification-2026-07-28.md), `apps/rag/eval/README.md`.

## Technical context

| | |
|---|---|
| Stack | Python 3.13, one Poetry project and one `.venv` per app, as `apps/rag` is. FastAPI, uvicorn and httpx there. The two new apps use **`httpx2`**: the `mcp` package is built on it and its client takes no other (found at R-020) |
| MCP | The official `mcp` package, **2.3.x, pinned exactly**. Its 2.x API is not the 1.x API: read <https://py.sdk.modelcontextprotocol.io/> before writing a line. The specification's own site does not answer from this network; research R10 has its text |
| Model | `qwen2.5:7b-instruct-q8_0` through Ollama 0.40.16 on loopback, `/api/chat` with `tools`. Temperature 0, a fixed seed, the model kept resident. Nothing else is called |
| Ports | knowledge 8001 (as now), tool door **8002**, host **8003**. All on loopback |
| Storage | The existing pgvector database on 5434. The door and the host store nothing |
| Tests | pytest. Unit tests need no model, no database and no network |
| Not added | `openai`, or any cloud SDK. A dependency in `apps/rag` for the sake of the new apps |

Two prototypes exist at `/Users/kaluarichama/Claude/mula-tariff-tool-probe/`. They are reference
only: one run each, written by a reviewer who knew the failure list. Do not copy their tools.

## Constraints check

- **Nothing leaves the machine** (ADR 0009). The structural test that guards `apps/rag` is repeated
  for both new apps.
- **The question is never logged**, and now neither is a tool argument, a `said` value or the
  prose (contract §8). Each app formats its log lines in one module, and a test reads them.
- **The control is untouched.** Nothing here reads or writes `rag-multimodal-demo`.
- **`main` is the release line, and moving it is deliberate.** Work happens on a branch per slice;
  nothing is pushed or merged without the user's word.

## Structure

```
AGENTS.md, CLAUDE.md                 new: project instructions (CLAUDE.md is "@AGENTS.md")
Makefile                             + tools, assistant, check-tools, check-assistant,
                                       calibrate, scenarios-live, conversations-dev

apps/tools/                          new — the tool door
  pyproject.toml                     mcp (pinned), httpx2, a JWT library
  NOTES.md                           what the SDK documentation says, with links, before any code
  src/tools_door/
    server.py                        the MCP server; tools registered by scope
    auth.py                          token verification; scopes → tool list
    context.py                       reads com.kalu.mula/context from _meta
    facts.py                         its own client-credentials token; calls the plain API
    knowledge.py                     POST /search                                   (M2c)
    tools/lookup_fee.py …            one file a tool: description, schema, mapping
    log.py                           the only place a log line is formatted
  tests/                             a fake facts server; a local key and JWKS; a scripted client

apps/assistant/                      new — the host
  pyproject.toml                     starlette, uvicorn, httpx2, mcp (client side)
  src/assistant/
    api.py                           POST /v1/assist/turns, NDJSON
    loop.py                          the loop and its limits
    model.py                         Ollama chat with tools
    door.py                          MCP client: own token, fetched by the host and sent as a header; context in _meta
    hooks.py                         repairs and words-said; no figures in prose; receipts
    blocks.py, render.py             tool result → block → text
    memory.py                        the two arrangements; the host stores nothing in either.
                                     It holds no sentence the model is shown (FR-R-18)
    log.py
    profiles/customer-app.md         the standing orders
    skills/fees/                     SKILL.md, the tools it may use, its templates
  tests/                             a scripted model and a fake door
  eval/                              README, sets, designs, runner, scorer, results;
                                     the calibration command and what it records

apps/rag/                            changed at M2c
  src/rag/main.py                    + POST /search; /health says what it serves
  src/rag/ingest_pdf.py              an audience field, customer by default; nothing tagged yet
  intake/figure_lint.py
infra/migrations/                    the audience column
```

## The loop

```
turn(messages, profile, context):
    said  = the user messages                      # the only trusted words
    for step in 1 .. MAX_MODEL_CALLS:              # default 4
        reply = model(profile + skill + the conversation as one message, tools)
        if reply has no tool calls: break
        if reply asks only for lookups already dropped this turn:
            break                                  # the model was told nothing new: stop asking it
        for call in reply.tool_calls:
            call   = repair(call, said)            # a number out of a name; another form of a word
            call   = words_said(call, said)        # drop what the customer did not say
            if nothing is left to look up: remember it as dropped; next call
            if this lookup was already made this turn: skip it
            result = door.call(call, context)      # context travels in _meta
            hold block(result)                     # code renders it; nothing is sent yet
        if every result this turn rendered to a block and only one tool was asked for:
            break                                  # no second model call
    count the model's sentence, and send none of it  # the first version: contract §11.26
    if there is no block:
        text = the host's own sentence
    receipts(blocks)                               # an unmatched figure: one `failed` line, nothing else
    send blocks, sources, completed(outcome, text, stats)
```

Until the build checkpoint this sketch sent each block as its lookup returned and ran the
receipts check after. The host was built that way, so a turn the check failed had already sent a
block. The order above is the contract's §11.21.

Until 3 December 2026 it also sent the model's sentence, when a lookup was behind it and it
held no figure, and it asked the model again after a dropped lookup until the bound of four.

Decisions inside it, each stated so that it can be measured:

- **The short-circuit.** When one lookup answers the turn, code renders and the model is not asked
  again. For fees this is safe and saves the slower half of the turn. For two-part questions it
  may cost the second half, so M2c runs it against "always ask again" as two arms.
- **The words-said check.** Tokens, not substrings: "send KES 3,000 to M-Pesa" accounts for
  `service="send to M-Pesa"`. A number matches after separators and a `k` or `m` suffix are
  normalised. Spelled-out numbers are not handled in v1; the argument is dropped and the lookup
  asks for the amount.
- **The repairs, before it** (FR-R-19; the user, 2 December 2026). The real model does not pass
  `service="send to M-Pesa"` for that question. It passes `service="send KES 3,000"` and a
  provider, and often no amount. So code takes a number and a currency word out of a name, and
  makes the number the amount when the call has none and the customer wrote it as money. A word
  of a name also counts as said in another form of itself, or spaced or hyphenated another way.
  An amount gets no such allowance. Each repair is counted in the turn's `stats`. The stem
  that finds another form is crude on purpose, and one ending needs a list: "-ly" comes off
  only where what is left is a word of time (the user, 3 December 2026). Off any other word
  it joined "personally" to "personal" and "swiftly" to "SWIFT".
- **No sentence of the model's is sent** (FR-R-21; the user, 3 December 2026). The answer is
  the blocks, or the host's sentence where there is none. The scan for figures and price words
  still runs over what the model wrote, for the counts in `stats`, and nothing of it is logged.
  `prose` comes back at M2c, with the explaining skill.
- **A dropped lookup that is asked for again ends the turn** (FR-R-16). The host answers a
  dropped lookup with an empty result, so the model learns nothing from it and asks the same
  again. The turn ends at the first reply that asks for nothing but lookups already dropped:
  two model calls, where the checkpoint's three such turns took four, at 9 to 10 seconds each.
  A reply that asks for something new beside them goes on as before.
- **Nothing else drops a lookup.** The rule that dropped one for carrying no word of the
  customer's last message is taken out, with its count in `stats` and its test.
- **Templates.** A block's text uses only the row's own words and the values asked about. No
  template composes a figure, and none omits a condition. In the first iteration that text is what
  the customer reads in the app's existing bubble and hears through its existing speech, so it is
  plain lines, with figures written as the tariff writes them.
- **Memory.** The host stores nothing in either arrangement; the conversation comes with each
  request. In B the model is shown the customer's messages only. In A it is also shown the
  assistant's earlier answers, as the channel sends them back. B is the target. At the build
  checkpoint both went wrong on a follow-up: in B the model looked up the earlier questions
  again and their answers were shown again; in A it answered from the earlier answer without a
  lookup. The development conversations of FR-R-38 are what both are worked on.
- **One message.** Since `44fc68a` the model is shown one message in both arrangements: what
  came before, as context, then the customer's new message, named as the one to look up. The
  user kept it on 3 December 2026. The two sentences that say so were constants in
  `memory.py`. They move to the profile, word for word, so that the digest covers them and the
  model is shown exactly what it was shown before.
- **The model's prompt does not change in this round.** The fee service's words are being
  grown, at the same time, on what the current profile passes
  (`calibration-lookups-9af27db.json`). The model is deterministic: the same prompt gives the
  same lookups. A reworded profile gives other lookups, and the words would then be grown on
  lookups the model no longer makes.

**As built at M2a-build (`f65e1b5`).** Starlette and uvicorn, not FastAPI: the host has one route
that streams lines and one that reports health. Every sentence the host says in its own words is
in `skills/fees/sentences.json`. A lookup that fails ends the turn with one `failed` line and a
code. The model is `qwen2.5:7b-instruct-q8_0` at temperature 0, seed 7, with a context of 4096
and kept resident for thirty minutes.

## The door

The door is an adapter and stays thin. `tools/list` is built from the caller's scopes and marked
`private`. A tool handler does four things: read context from `_meta`, map arguments to the plain
API's parameters, call it with the door's own token, return the typed outcome unchanged as
`structuredContent` and as text.

It speaks one revision. Whatever the SDK does by default about older callers, the door refuses them
and says which revision it speaks.

**As built at M1b (`28ef9c3`).** The SDK does serve older callers by default, and has no setting to
stop it. So the door assembles its HTTP app from the SDK's public classes, and puts a gate of its
own after authentication and before the SDK's session manager. The gate decides on the same
`MCP-Protocol-Version` header the SDK routes on, and answers with the SDK's own rejection. This is
why `mcp` is pinned exactly: the door leans on how the SDK's pieces fit together, and a test fails
if the pin moves.

**The host's token, for M2a.** The host fetches its own client-credentials token, with the secret
in the request body, and sends it as a header on the HTTP client it gives the SDK. It does not use
the SDK's `ClientCredentialsOAuthProvider`: that sends the secret as HTTP Basic by default, which
`auth-service` refuses, and it looks for protected-resource metadata, which the door does not
publish (contract §10.6, §11.11).

**Two libraries write what must not be written, unless held.** `httpx2` logs each request's URL at
INFO, and the facts API takes the customer's words in its query string. The SDK's client logs every
message it sends at DEBUG, arguments included. The door holds both; the host must too, and its log
test captures every logger in the process, not only its own.

A third line, found at `33037d8` and held since `7dbd295` (R-034): the SDK's server side writes the
value of a refused `Origin` or `Host` header at WARNING. Only a caller with a valid token reaches
it. It is not a question, and it is not on the contract's list of what a log may hold. Measured
with 35 odd calls: no other header, method, name, context or body of the caller's reaches a line
the door writes. The door holds that logger at ERROR, so a refused `Origin` or `Host` now writes no
line at all; the caller has the status.

**The comparison, as built (`33037d8`).** `make compare-tools` is R-032 as a command: each oracle
call through the SDK's client with a caller's token, the same call to the plain API with the
door's own, the two compared value for value with each number as written. It prints counts and
ids. It has no test of its own; the coordinator's check changed answers on the way and the
command named each one.

## Registered runs

`apps/assistant/eval/README.md` restates the protocol this repository already follows: sets
committed before the code they test; a design file committed before the run, naming arms, sets,
gates and scorer; one run; scores from saved outputs; every judgement recorded.

- **Sets** extend the existing item shape with `turns`, and for fee items a `gold` row label and
  fee text.
- **The runner** posts to `/v1/assist/turns` and saves every NDJSON line.
- **The scorer** is mechanical for rows. It compares the rows an answer shows with the gold rows
  (the user, 2 December 2026, at the build checkpoint):
  - exactly the gold rows: answered;
  - every gold row, with other bands or other services beside them: not wrong, not counted as
    answered, and reported as a count of its own;
  - a row that is not a gold row, without every gold row beside it: WRONG. That is another
    service's rows alone, the wrong band alone, or any row where the gold has none;
  - gold rows only, and not all of them: PARTIAL.

  Rows are matched by the fee service's row id, and never by the text of a service's name or a
  label. The two repositories do not write them alike: the sets say "Card replacement" where
  the fee service says "Card replacement (lost, stolen or damaged)", and a tariff cell that
  ends "(free on Mula Plus)" is two rows in the fee service. The design holds a table from
  each gold row to its row id, made from the tariff and from no result. This is the
  coordinator's finding at the checkpoint of 2 December 2026, where the checks match a service
  by the start of its name. The design is the user's to approve.

  Any currency amount or percentage in a sentence that is not in the gold is WRONG. Prose is
  judged by hand. The scorer also flags every price word in prose: free, no charge, waived and
  their kin, listed in the design. Each is judged, and one that states a price the gold does
  not give is WRONG (the user, 2 December 2026). Since 3 December 2026 the host sends no
  sentence of the model's (FR-R-21), so in its arm these have only the host's own sentences to
  read, and the scorer checks that no `prose` line was sent. They still judge the baseline's
  answers. The first wording of this bullet called any row that is not the gold row wrong. The
  contract's matching rule returns every row the customer's words cover, so that wording
  failed the run on an answer that is broad and true.
- **The baseline arm** for Gate 2 is today's `/query`, on the same set, the same day, **run
  twice**: as it runs, on `qwen2.5` at 4-bit, and on the 8-bit build the host uses. The second
  is a second instance on another loopback port with only the answer model changed; the one on
  8001 is left as it is. The mark is the better of the two, and both are reported (the user,
  2 December 2026).

**Before a run: the check on questions that are not held out** (FR-R-38). Three commands, each
with the real model, the real door and the real fee service, and none touching a held-out set.

- `make calibrate` runs the 118 calibration questions, one turn each. It records, for each, what
  reached the door and what came back, and prints what the customer got: rows of the service
  asked about and no other; those rows beside other services'; other services' rows only; told
  it is not in the tariff; the turn failed; asked which was meant; the host's sentence with no
  lookup. It prints the mark and whether it is met. What it records is also what `mula-backend`
  grows the fee service's words on.
- `make scenarios-live` runs scenarios 7, 10, 11 and 12 in both memory arrangements and fails
  when a block or an outcome is not what the spec states. It does not judge the model's wording.
- `make conversations-dev` runs the development conversations in both arrangements and prints,
  for each turn, the services shown beside the service that turn asks about.

Since 3 December 2026 the last two decide on one arrangement: the one the host runs in,
`ASSIST_MEMORY`, which is B unless it is set. The other is still run, printed and recorded,
under its own heading, and does not change the command's result. Each of the two writes a
record beside the calibration's, so that what was measured can be read later and not only
watched.

At the build checkpoint the coordinator ran the first two by hand, on a throwaway backend:
`specs/assistant-platform/calibration-lookups-f65e1b5.json` in the Documentation folder holds
what was recorded.

## Phases

| Phase | Covers | Ends at |
|---|---|---|
| 0 | R0 | `main` confirmed as the release line, `AGENTS.md` in place |
| 1 | R1 | sets committed and reviewed — no model needed |
| 2 | R2 | **Checkpoint M1b** — needs `facts-service` at M1a and the credentials |
| 3 | R3 | **Checkpoint M2a** |
| 4 | R4 | **Checkpoint M2c** |
| 5–7 | R5, R6, R7 | detailed when M2a has passed |

## Unverified — check, do not assume

- ~~Whether the model's tool calls are stable across repeated runs at temperature 0.~~ Checked
  at M2a-build: the same question five times gives the same tool call, the same blocks and the
  same text, at temperature 0 with a fixed seed.
- ~~The context window a turn needs once several tools and a skill are loaded.~~ Checked at
  M2a-build with the profile, the fees skill and one tool: about 680 prompt tokens a turn, in a
  context of 4096. To be checked again when a second tool is loaded, at M2c.

Checked at M1b, and written down in `apps/tools/NOTES.md`: how the server is held to one revision
and what it does by default for older callers; how a handler reads `_meta` and how the client sets
it; how a tool list is built per caller and `cacheScope` set; and what the SDK's token
verification expects as the audience, which is nothing (contract §11.15).
