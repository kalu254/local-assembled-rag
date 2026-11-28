"""Structure-aware chunking for the PDF corpus.

One chunk per document section, where a section starts at a heading. Tables are extracted
as tables (cells intact) and are never split across chunks unless a single table exceeds
the size limit on its own; a table that continues onto the next page is merged back into
one. Running footers are dropped.

Why: the previous splitter worked page by page on whitespace. In this corpus no page
reached its 500-word limit, so every chunk was a whole page: sections that crossed a page
break were cut in two, and three tables (the transfer fee table in the fees schedule among
them) were split across chunks. Line-based text also interleaved the columns of multi-line
table cells.

Heading detection is derived from the synthetic corpus: section headings are bold and
larger than body text (Helvetica-Bold 14 over Helvetica 10), the document title is the
largest text on the first page. Real bank documents will need this re-checked.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

import pdfplumber

# Glyphs the Symbol font maps to the wrong Unicode in these PDFs. Without this, "Help ->
# Report a problem" reads "Help fi Report a problem" and "~ KES 6,700" loses its "~".
_SYMBOL_FONT_MAP = {"ﬁ": "→", "»": "≈"}
_CID_MAP = {"(cid:127)": "•"}

# Lines whose top is this close to the bottom edge are running footers ("... Page 2").
_FOOTER_MARGIN = 50
# A table is split only if it alone would overflow the embedder (nomic-embed-text, 2,048
# tokens). Measured on table chunks of both corpora: 1.16-1.54 tokens per word, so 1,000
# words is ~1,540 tokens at the densest, with headroom. Splitting a table repeats its first
# row as a header, which is wrong for tables with internal sub-headers.
TABLE_MAX_WORDS = 1000
_NUMBERED_STEP = re.compile(r"^\d+\s")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Chunk:
    text: str
    page: int
    pages: list[int]
    section_path: str
    # True if any block the chunker classified as a table is in this chunk. Stored in
    # meta.has_table so /query can route table-backed questions (eval/ROUTING.md).
    has_table: bool = False


@dataclass
class _Para:
    text: str
    page: int

    def render(self) -> str:
        return self.text

    def words(self) -> int:
        return len(self.text.split())


@dataclass
class _Table:
    rows: list[list[str]]
    pages: list[int]

    @property
    def page(self) -> int:
        return self.pages[0]

    @property
    def header(self) -> list[str]:
        return self.rows[0]

    def render(self) -> str:
        return "\n".join(" | ".join(row) for row in self.rows)

    def words(self) -> int:
        return len(self.render().split())


@dataclass
class _Section:
    heading: str | None
    blocks: list = field(default_factory=list)


def _clean_cell(cell: str | None) -> str:
    return " ".join((cell or "").split())


def _fix_glyphs(page) -> None:
    for ch in page.chars:
        if ch["fontname"].endswith("Symbol") and ch["text"] in _SYMBOL_FONT_MAP:
            ch["text"] = _SYMBOL_FONT_MAP[ch["text"]]


def _clean_text(text: str) -> str:
    for cid, repl in _CID_MAP.items():
        text = text.replace(cid, repl)
    return " ".join(text.split())


def _is_bold(fontname: str) -> bool:
    return "Bold" in fontname and "Oblique" not in fontname and "Italic" not in fontname


def _read_blocks(pdf) -> tuple[str, list[tuple[str, object]]]:
    """Returns the document title and a flat, reading-order list of (kind, block).

    kind is "heading", "para" or "table".
    """
    sizes = Counter(round(ch["size"], 1) for p in pdf.pages for ch in p.chars)
    body_size = sizes.most_common(1)[0][0] if sizes else 10.0

    # A bottom-margin line is a running footer only if it repeats (digits ignored, so "Page 2"
    # matches "Page 1") on at least two pages. Otherwise it is a document-level note, kept for
    # the preamble: the one-page Equity poster states "All charges are exclusive of taxes |
    # Revised in February 2025" there, which applies to every table.
    def _footer_key(text):
        return re.sub(r"\d+", "#", _clean_text(text))
    margin_lines = Counter()
    for page in pdf.pages:
        # Glyphs first: pdfplumber caches extracted text, so any extraction before this
        # would freeze the unfixed glyphs ("Help fi Report") for the rest of the run.
        _fix_glyphs(page)
        for key in {_footer_key(l["text"]) for l in page.extract_text_lines()
                    if l["top"] > page.height - _FOOTER_MARGIN}:
            margin_lines[key] += 1

    title = ""
    out: list[tuple[str, object]] = []
    for pnum, page in enumerate(pdf.pages, start=1):
        tables = page.find_tables()
        # A "table" whose region encloses other detected tables is a page frame, not a table:
        # on the Equity tariff poster the outer border is detected as a 2x2 table holding the
        # whole page's text (2,774 words) and duplicating every real table inside it.
        def _encloses(a, b):
            return a is not b and a.bbox[0] <= b.bbox[0] + 1 and a.bbox[1] <= b.bbox[1] + 1 \
                and a.bbox[2] >= b.bbox[2] - 1 and a.bbox[3] >= b.bbox[3] - 1
        tables = [t for t in tables if not any(_encloses(t, u) for u in tables)]
        boxes = [t.bbox for t in tables]
        items: list[tuple[float, str, object]] = []

        for t in tables:
            rows = [[_clean_cell(c) for c in row] for row in t.extract()]
            rows = [r for r in rows if any(r)]
            if rows:
                items.append((t.bbox[1], "table", _Table(rows, [pnum])))

        # Exclude table regions character by character, not line by line: on a multi-column
        # layout one text line runs across several columns, and a line-level test let a whole
        # page of table text leak into the prose (Equity tariff guide: one 2,774-word chunk).
        def _outside_tables(obj, boxes=boxes):
            if obj.get("object_type") != "char":
                return True
            return not any(b[0] - 1 <= obj["x0"] and obj["x1"] <= b[2] + 1 and
                           b[1] - 1 <= obj["top"] and obj["bottom"] <= b[3] + 1 for b in boxes)

        all_lines = page.extract_text_lines()
        lines = page.filter(_outside_tables).extract_text_lines() if boxes else all_lines
        if pnum == 1 and all_lines:
            largest = max(round(l["chars"][0]["size"], 1) for l in all_lines)
            title_lines = [l for l in all_lines if round(l["chars"][0]["size"], 1) == largest]
            title = _clean_text(" ".join(l["text"] for l in title_lines))

        prev_bottom = None
        for line in lines:
            top, bottom = line["top"], line["bottom"]
            if top > page.height - _FOOTER_MARGIN:
                if margin_lines[_footer_key(line["text"])] < 2 and _clean_text(line["text"]):
                    out.append(("note", _Para(_clean_text(line["text"]), pnum)))
                continue
            text = _clean_text(line["text"])
            if not text or (pnum == 1 and text == title):
                prev_bottom = bottom
                continue
            chars = [c for c in line["chars"] if c["text"].strip()]
            size = max(round(c["size"], 1) for c in chars)
            if size > body_size and all(_is_bold(c["fontname"]) for c in chars):
                items.append((top, "heading", text))
                prev_bottom = bottom
                continue

            first_size = round(chars[0]["size"], 1)
            starts_item = text.startswith("•") or (
                _NUMBERED_STEP.match(text) and first_size > body_size
            )
            gap = top - prev_bottom if prev_bottom is not None else None
            new_para = starts_item or gap is None or gap > 0.8 * body_size
            if not new_para and items and items[-1][1] == "para":
                items[-1][2].text += " " + text
            else:
                items.append((top, "para", _Para(text, pnum)))
            prev_bottom = bottom

        items.sort(key=lambda it: it[0])
        out.extend((kind, block) for _, kind, block in items)
    return title, out


def _table_title(table: "_Table") -> str | None:
    """The table's own title, if its first cell reads as one (mostly capitals)."""
    first = table.rows[0][0] if table.rows and table.rows[0] else ""
    # Judge the part before any parenthetical: "MOBILE MONEY WALLET (Telco charges apply)".
    letters = [ch for ch in first.split("(")[0] if ch.isalpha()]
    if len(letters) >= 3 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.8:
        return first
    return None


def _sections(blocks: list[tuple[str, object]]) -> list[_Section]:
    # A document with no detectable headings (e.g. a one-page tariff poster whose section
    # titles are body-size first rows of its tables) gets one section per titled table, so
    # section_path carries the table's own title instead of only the document's.
    headless = not any(kind == "heading" for kind, _ in blocks)
    sections = [_Section(heading=None)]
    for kind, block in blocks:
        if kind == "note":
            sections[0].blocks.append(block)
            continue
        if kind == "heading":
            sections.append(_Section(heading=block))
            continue
        if headless and kind == "table" and _table_title(block):
            sections.append(_Section(heading=_table_title(block)))
            sections[-1].blocks.append(block)
            continue
        current = sections[-1]
        last = current.blocks[-1] if current.blocks else None
        if (
            kind == "table"
            and isinstance(last, _Table)
            and len(last.header) == len(block.header)
            and block.page == last.pages[-1] + 1
        ):
            # A table carried over a page break: merge, dropping the repeated header.
            rows = block.rows[1:] if block.header == last.header else block.rows
            last.rows.extend(rows)
            last.pages.append(block.page)
            continue
        current.blocks.append(block)
    return [s for s in sections if s.blocks]


def _split_oversized(block, max_words: int) -> list:
    """Breaks a single block that is larger than max_words on its own."""
    if isinstance(block, _Table):
        header, body = block.rows[0], block.rows[1:]
        parts, current = [], []
        for row in body:
            candidate = _Table([header, *current, row], block.pages)
            if current and candidate.words() > max_words:
                parts.append(_Table([header, *current], block.pages))
                current = []
            current.append(row)
        parts.append(_Table([header, *current], block.pages))
        return parts
    sentences, parts, current = _SENTENCE_END.split(block.text), [], []
    for s in sentences:
        if current and len(" ".join([*current, s]).split()) > max_words:
            parts.append(_Para(" ".join(current), block.page))
            current = []
        current.append(s)
    parts.append(_Para(" ".join(current), block.page))
    return parts


def pack_section(path: str, heading: str | None, blocks: list, max_words: int,
                 skipped: list[str] | None = None) -> list[Chunk]:
    """Packs one section's blocks into chunks of at most max_words, at block boundaries.

    Each chunk starts with the section heading so it stands on its own for the embedder and
    for the generator. A table is only split when it alone exceeds max_words, and each part
    repeats the header row.
    """
    head = heading or ""
    budget = max(max_words - len(head.split()), 1)
    pieces = []
    for b in blocks:
        if isinstance(b, _Table):
            if b.words() > TABLE_MAX_WORDS:
                # Splitting a table needs the right header for every part, and "repeat row 1"
                # is wrong for tables with internal sub-headers: it put Equity's business
                # account rows under the personal-account header. A fee table under the wrong
                # header is worse than an absent one, so it is skipped and reported, never split.
                if skipped is not None:
                    skipped.append(f"{path}: table of {b.words()} words on page(s) {b.pages} "
                                   f"exceeds {TABLE_MAX_WORDS} and was NOT ingested "
                                   f"(first row: {' | '.join(b.rows[0])[:80]!r})")
                continue
            pieces.append(b)
        else:
            pieces.extend(_split_oversized(b, budget) if b.words() > budget else [b])

    groups, current, used = [], [], 0
    for p in pieces:
        if current and used + p.words() > budget:
            groups.append(current)
            current, used = [], 0
        current.append(p)
        used += p.words()
    if current:
        groups.append(current)

    chunks = []
    for g in groups:
        body = "\n\n".join(p.render() for p in g)
        pages = sorted({pg for p in g for pg in (p.pages if isinstance(p, _Table) else [p.page])})
        chunks.append(
            Chunk(
                text=f"{head}\n\n{body}" if head else body,
                page=pages[0],
                pages=pages,
                section_path=path,
                has_table=any(isinstance(p, _Table) for p in g),
            )
        )
    return chunks


def chunk_pdf(path: str, max_words: int = 500, skipped: list[str] | None = None) -> list[Chunk]:
    """Chunks a PDF. Tables too large to embed are not ingested; each is described in
    `skipped` (pass a list to receive them) and the caller must report them."""
    with pdfplumber.open(path) as pdf:
        title, blocks = _read_blocks(pdf)
    chunks: list[Chunk] = []
    for section in _sections(blocks):
        sp = f"{title} > {section.heading}" if section.heading else title
        chunks.extend(pack_section(sp, section.heading, section.blocks, max_words, skipped))
    return chunks
