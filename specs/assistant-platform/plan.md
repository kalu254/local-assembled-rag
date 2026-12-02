# Plan — `local-assembled-rag` · assistant platform

**How to build it.** What and why are in [spec.md](spec.md); the steps are in [tasks.md](tasks.md).

**Date:** 2026-12-01 · **Status:** approved by the user, 2026-12-02; that day's rulings are applied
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
Makefile                             + tools, assistant, check-tools, check-assistant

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
  pyproject.toml                     fastapi, uvicorn, httpx2, mcp (client side)
  src/assistant/
    api.py                           POST /v1/assist/turns, NDJSON
    loop.py                          the loop and its limits
    model.py                         Ollama chat with tools
    door.py                          MCP client: own token, fetched by the host and sent as a header; context in _meta
    hooks.py                         words-said; no figures in prose; receipts
    blocks.py, render.py             tool result → block → text
    memory.py                        the two arrangements
    log.py
    profiles/customer-app.md         the standing orders
    skills/fees/                     SKILL.md, the tools it may use, its templates
  tests/                             a scripted model and a fake door
  eval/                              README, sets, designs, runner, scorer, results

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
        reply = model(profile + skill + trimmed conversation, tools)
        if reply has no tool calls: break
        for call in reply.tool_calls:
            call   = words_said(call, said)        # drop what the customer did not say
            result = door.call(call, context)      # context travels in _meta
            emit block(result)                     # code renders it, now
        if every result this turn rendered to a block and only one tool was asked for:
            break                                  # no second model call
    prose = no_figures(reply.text)                 # dropped whole if it holds one
    receipts(blocks, prose)                        # fail closed on an unmatched figure
    emit prose, sources, completed(outcome, text, stats)
```

Decisions inside it, each stated so that it can be measured:

- **The short-circuit.** When one lookup answers the turn, code renders and the model is not asked
  again. For fees this is safe and saves the slower half of the turn. For two-part questions it
  may cost the second half, so M2c runs it against "always ask again" as two arms.
- **The words-said check.** Tokens, not substrings: "send KES 3,000 to M-Pesa" accounts for
  `service="send to M-Pesa"`. A number matches after separators and a `k` or `m` suffix are
  normalised. Spelled-out numbers are not handled in v1; the argument is dropped and the lookup
  asks for the amount.
- **Templates.** A block's text uses only the row's own words and the values asked about. No
  template composes a figure, and none omits a condition. In the first iteration that text is what
  the customer reads in the app's existing bubble and hears through its existing speech, so it is
  plain lines, with figures written as the tariff writes them.
- **Memory.** Arrangement A keeps the turn's tool results in the conversation the model sees.
  Arrangement B rebuilds from the customer's messages each turn and keeps nothing. B is the target.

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
- **The scorer** is mechanical for figures: a block row that is not the gold row, or any currency
  amount or percentage in the answer that is not in the gold, is WRONG. Prose is judged by hand.
- **The baseline arm** for Gate 2 is today's `/query`, on the same set, the same day.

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

- Whether the model's tool calls are stable across repeated runs at temperature 0.
- The context window a turn needs once several tools and a skill are loaded.

Checked at M1b, and written down in `apps/tools/NOTES.md`: how the server is held to one revision
and what it does by default for older callers; how a handler reads `_meta` and how the client sets
it; how a tool list is built per caller and `cacheScope` set; and what the SDK's token
verification expects as the audience, which is nothing (contract §11.15).
