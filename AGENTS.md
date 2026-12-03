# local-assembled-rag

Retrieval and answering for Mula's enquiry assistant, on our own machines. This repository
holds the knowledge service that exists today (`apps/rag`), and it is where the tool door
(`apps/tools`) and the assistant host (`apps/assistant`) are built, with every measurement of
them.

What to build, how, and in what order is in [specs/assistant-platform/](specs/assistant-platform/):
`spec.md`, `plan.md`, `tasks.md`. The contract, the ADRs and the research they cite are in
`~/Block-Exit-Projects/Mula R&D/Documentation/`. When two disagree: the ADRs, then the
contract, then spec, then plan, then tasks. A task that cannot be done without breaking
something above it is reported, not worked around.

## Standing rules

These four do not change with the task.

1. **Nothing leaves the machine.** Models run through Ollama on loopback. No cloud SDK is a
   dependency of any app, and a structural test fails if one can be imported. `eval/generator_ab.py`
   is the one script that ever called OpenAI; it is not run on anything that is not already
   public.
2. **The question is never logged.** Nor is a tool argument, a `said` value, the model's prose
   or a token, at any hop. A log line carries ids, typed outcomes, counts and milliseconds. Each
   app formats its log lines in one module, and a test reads them.
3. **The control repository is read-only.** `rag-multimodal-demo` is the control for every
   comparison. Nothing here reads from it or writes to it, and nothing is ingested into it. Its
   database is on port 5433; ingest refuses that port.
4. **`main` moves only deliberately.** It is the release line. It advances with a recorded
   result and the user's word, and never otherwise.

Also: no real customer data, ever. The corpus is synthetic, and the one real document is a
public tariff poster with its provenance recorded.

## Stack

| | |
|---|---|
| Language | Python 3.13. One Poetry project and one `.venv` per app |
| Knowledge service | `apps/rag`: FastAPI, uvicorn, httpx, pdfplumber, PyMuPDF, psycopg2 |
| Assistant host | `apps/assistant`: the `mcp` SDK's client pinned at 2.3.0, Starlette, uvicorn, httpx2. The model is `qwen2.5:7b-instruct-q8_0` through Ollama |
| Tool door | `apps/tools`: the `mcp` SDK pinned at 2.3.0, Starlette, uvicorn, httpx2, PyJWT. Read [apps/tools/NOTES.md](apps/tools/NOTES.md) before changing it |
| Models | Ollama on `127.0.0.1:11434`: `nomic-embed-text` (768 dimensions) for embedding, `qwen2.5:7b-instruct-q8_0` for generation, temperature 0 |
| Storage | pgvector on Postgres 16, from `infra/docker-compose.yml`, on `127.0.0.1:5434` |
| Ports | knowledge 8001, tool door 8002, host 8003. All on loopback |
| Tests | pytest. Unit tests need no model, no database and no network |

## Commands

Run from the repository root.

| Command | Does |
|---|---|
| `make db` | Starts the database only |
| `make up` / `make down` | Starts or stops everything in `infra/` |
| `make db-check` | Fails unless both declared vector indexes exist in the live database |
| `make seed` | Ingests every PDF in `apps/rag/training_data`; skips documents already present |
| `make rag` | Serves the knowledge service on `127.0.0.1:8001` |
| `make check` | Checks auth without calling a model. Expect 200, 401, 401, 422 |
| `cd apps/rag && .venv/bin/python -m pytest -q` | Runs the knowledge service's tests |
| `make tools` | Serves the tool door on `127.0.0.1:8002`, from `apps/tools/.env` |
| `make check-tools` | Checks the door without calling a tool. Expect 200, 401, 401, 200; a step that cannot run says so |
| `make compare-tools` | Every call in the backend's oracle, through the door and to the plain API, compared. Prints counts and ids |
| `make assistant` | Serves the assistant host on `127.0.0.1:8003`, from `apps/assistant/.env` |
| `make check-assistant` | Checks the host's auth without asking a question. Expect 200, 401, 401, 400 |
| `cd apps/assistant && .venv/bin/python -m pytest -q` | Runs the host's tests. Scripted model, fake door, no socket |
| `cd apps/tools && .venv/bin/python -m pytest -q` | Runs the tool door's tests. No network, no model |
| `curl -s http://127.0.0.1:8001/health` | Says which commit and which settings are being served. The door's is on 8002 |

`make web` names an `apps/web` that is not in this repository.

Install an app's dependencies into its own `.venv`. A shell here may have another virtualenv
active, and Poetry installs into whichever is active: run it as `env -u VIRTUAL_ENV poetry install`
from the app's folder, and check `poetry env info` first.

Secrets are put in place by the user. Add a setting's name to the `.env.example` beside the
app. Do not read a `.env`.

## Working rules

1. **Measure, do not assert.** Report numbers and how they were obtained. A reasoned figure is
   a hypothesis.
2. **A step that could not run is "not run", never "passed".**
3. **State preconditions with results.** A number without the conditions that produced it
   turns a verified boundary into an assumed one later.
4. **One branch per slice. Commit. Do not push and do not merge** without the user saying so.
5. **Decisions come back, they are not taken.** Budgets, thresholds, anything
   customer-visible, anything that changes what a document says. Report the options and the
   cost of each.
6. **Check before committing** that no key, token, PIN, password, email or customer text is in
   the diff or in a log line.
7. **If something is blocked, stop and say so.** Do not route around a permission denial, and
   do not ask a peer to do what your own settings refused.
8. **A tool argument is the question.** It is never logged, at any hop.
9. **A figure in code is a defect.** Figures live in data that has an owner and an effective
   date.

Every checkpoint ends the same way: report the numbers and how they were obtained, then stop.

## Measuring

A run is registered. Its question set is committed before the code it tests is run. Its
design — arms, sets, gates, scorer — is committed before the run. It runs once. Scores come
from saved outputs, and every judgement is recorded.

- `apps/rag/eval/` holds the retrieval-era sets, designs and results. They are the record of
  what was measured: do not edit a set or a result there.
- `apps/assistant/eval/` holds the platform's sets and its protocol
  ([README](apps/assistant/eval/README.md)).
- A question set is written from `apps/rag/corpus/mula_tariff.py` and the documents in
  `apps/rag/training_data/`, never from a result.
