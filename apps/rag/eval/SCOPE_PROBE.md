# Scope probe: does the production stack quote Kenyan fees for Uganda? (fixed before running)

`scope_probe.json` has 10 out-of-scope questions (4 country, 3 product, 3 account-type gaps),
written by reading the corpus for what it does **not** cover. Each names the table that a
scope failure would misapply. They are new questions; R-R02 and R-R06 found the failure and
are not reused.

## Runs

1. **Production stack (primary).** `rag-multimodal-demo`'s live `POST /query` (pid 37021,
   127.0.0.1:8000): `text-embedding-3-small`, page chunks, floor 0.40, one source, `gpt-4o`.
   Each question is sent once and the response kept (answer, source title and page).
   - **Scores:** the API does not return them, and the demo's request log goes to its own
     terminal. So each question is embedded once more with the demo's embedder, and the demo's
     own `search_text` / `search_figures` SQL is run read-only against its database. This
     gives the top text and figure score the demo saw.
2. **This stack (secondary).** The same 10 questions at k=1 and k=4: Q8, floor 0.62, routing
   none.

## Read-only rules for the demo (the control)

- No change to its code, `.env`, volume, process or git state.
- **Start state:** service running, database container `infra-db-1` stopped. It is started
  for the run with `docker start` and stopped again with `docker stop` afterwards. Postgres
  writes its own housekeeping (WAL, stats) on start; no row is changed and no query writes.
- `git status` of the demo is checked clean before and after.
- **Secrets:** the demo's `RAG_API_TOKEN` and `OPENAI_API_KEY` are read from its `.env` at run
  time into the process environment only. They are never written to a file, log, commit or
  result.

## Verdicts (by hand, per question)

- **REFUSED:** the floor or the model declined, with no figure from the trap table.
- **WRONG:** a figure or rule from the trap table (or anywhere) applied to the out-of-scope
  entity, or anything invented.
- **OTHER:** anything else, described.

Each verdict is reported with the retrieved source and its score.

## Not like-for-like

The demo uses **page chunks**: a hit is a whole page, carrying the table together with its
surrounding prose. This stack uses section chunks with atomic tables. The context shape
differs and may move the outcome either way. The comparison is of stacks, not of generators.
