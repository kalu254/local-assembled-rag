# Real document intake: Equity Bank (Kenya) tariff guide

Provenance: `real_documents/PROVENANCE.md`. The document is public, contains no customer data,
and went into `local-assembled-rag` only. **Nothing was ingested into `rag-multimodal-demo`.**

## The three checks, before any conclusion

**As-is, the pipeline broke, and it broke safely.** As-is ingest got HTTP 400 from the
embedder on a 2,774-word chunk and wrote **nothing** (0 document rows). That outcome rests on
two earlier fixes made for other reasons:
- `truncate:false` (M3), without which the chunk would have been half-embedded silently;
- atomic ingest (M4), without which an empty document row would have been skipped forever.

**1. Section detection: 0 headings.** The poster's section titles are body-size (6 pt) first
rows of its tables, so the rule "bold and larger than body" finds nothing.
- *Fix:* in a document with no headings, each titled table becomes its own section.
- *Result:* 11 section paths, e.g. `… > MOBILE MONEY WALLET (Telco charges apply)`.

**2. Fee tables: extractable tables, no images.** Nothing vanished as a figure. Two pipeline
defects were found and fixed:
- **A page-frame "table".** The poster's border was detected as a 2×2 table holding the whole
  page: the 2,774-word chunk, duplicating every real table. My first diagnosis, multi-column
  lines leaking past the filter, was wrong. *Fix:* a table that encloses other tables is
  dropped.
- **Our chunker manufactured a scope corruption.** The accounts table (600 words) was split by
  "repeat row 1", which put the **business-account rows under the personal-account header**
  (Equity Ordinary, Junior, Teen …). We have spent days asking whether a model can tell that a
  table does not cover what was asked, while our own pipeline was relabelling which accounts
  a table covers, before anything was embedded.
  - *Fix:* tables are never split. One too large to embed (more than 1,000 words, from a
    measured 1.16–1.54 tokens per word) is **skipped and reported**, never split under a
    guessed header. Here, none was skipped.
- **A dropped scope note.** A one-page "footer" carried scope: "All charges are exclusive of
  taxes | Revised in February 2025". *Fix:* bottom-margin lines count as running footers only
  if they repeat across pages. This one is now in the preamble chunk.

**Regression guard.** `chunk_pdf` output on the 10 synthetic PDFs is byte-identical before
and after every fix (67 chunks, md5 of every text). No M2–M5 result moves. Writing the guard
caught one regression of my own on the way: an early extraction froze the unfixed
Symbol-font glyphs through pdfplumber's text cache.

**3. What landed.** 1 document, 12 chunks (11 with tables), no null section paths, all
768-dim. The corpus is now 11 documents and 79 chunks.
- **The mobile-money send table in the database matches the PDF** on all 19 bands, both
  columns. It was compared against a 300-dpi render of the PDF region
  (`real_equity_mobile_wallet_pdf_crop.png`), not against pdfplumber's own output.

## Scope signal present in the document (for the probe; no conclusion yet)

- "Intercountry Cash Services (Uganda, Rwanda, Tanzania & South Sudan)", priced in USD.
- "Foreign Currency Drafts (Drawn outside Kenya)".
- A mobile-wallet table that names exactly M-Pesa and Airtel Money.
- Account-type columns (Junior, Teen, Achievers Student, Supreme …).
- **No** "domestic" or "local" label on the PesaLink, RTGS or mobile-wallet tables.
