# Intake: one real, publicly published bank document

**Boundary.** The document is ingested into `local-assembled-rag` **only**.
`rag-multimodal-demo` is off-limits for ingestion: its ingest sends every chunk and figure to
OpenAI. This project's ingest refuses that database's port (5433) and cannot import `openai`
(M7). There is **no same-document comparison** with the demo.

**Stop before ingesting** if the document looks internal (no public source, "internal",
"confidential", draft marks) or contains anything resembling customer data (names, account
numbers, phone numbers attached to people). Say so, and go no further.

## Steps, in order. Report each before drawing any conclusion.

0. **Provenance.** Record the publisher, title, version or date, and where it is published.
   Store it under `real_documents/` (public, so it can be committed).
1. **Inspect before ingest.** Run `python intake/inspect_pdf.py <pdf>` and report:
   - What section detection does. The heading rule was tuned on synthetic fonts, so report
     what it finds, not what it should find.
   - Whether the fee tables are **extractable tables**, plain text, or **images**. Pages that
     are mostly image hold numbers that will silently not be ingested, because figures are not
     ingested.
   - The scope words the document itself uses ("domestic", currencies, countries, tiers).
2. **Ingest.** Use `make seed`-style ingest of that one file into this project's database.
3. **Verify what landed.** Run `python intake/verify_ingest.py <title> <fee word>` and report:
   - chunk count, section paths and table chunks;
   - **the fee table found in the database and read in full**, compared against the PDF.
4. **Only then: scope probe.** Read the document for what it does **not** cover (countries,
   products, account types, currencies). Write the questions and commit them before running.

**The hypothesis, stated so it can fail:** a published schedule states its own scope where
the synthetic corpus did not, and with that signal present the model declines out-of-scope
questions. One document is one observation, whichever way it comes out.
