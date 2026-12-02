"""Chunking against the synthetic corpus in training_data/, plus the splitting rules.

The corpus assertions are the M2 acceptance criteria: section_path populated, and no table
split across chunks, including the three that cross a page break.
"""
from pathlib import Path

import pytest

from rag.chunking import Chunk, _Para, _Table, chunk_pdf, pack_section

CORPUS = Path(__file__).resolve().parents[1] / "training_data"
PDFS = sorted(CORPUS.glob("*.pdf"))
# The superseded two-page fees schedule: still the right fixture for chunker behaviour across
# page breaks, and the reference the new tariff guide must preserve verbatim.
OLD_FEES = Path(__file__).resolve().parents[1] / "corpus" / "superseded" / "02_mula_fees_and_charges.pdf"


@pytest.fixture(scope="module")
def chunks() -> dict[str, list[Chunk]]:
    assert len(PDFS) == 10
    out = {p.name: chunk_pdf(str(p)) for p in PDFS}
    out[OLD_FEES.name] = chunk_pdf(str(OLD_FEES))
    return out


def _holding(chunks, name, *needles):
    """The chunks of one document that contain any of the needles."""
    return [c for c in chunks[name] if any(n in c.text for n in needles)]


# --- acceptance ------------------------------------------------------------------------


def test_every_chunk_has_a_section_path_under_its_document_title(chunks):
    for cs in chunks.values():
        title = cs[0].section_path
        assert all(c.section_path and c.section_path.startswith(title) for c in cs)


@pytest.mark.parametrize(
    "name, first_row, last_row",
    [
        # Each of these tables starts on one page and continues on the next.
        ("02_mula_fees_and_charges.pdf", "Mula to Mula", "International transfer (SWIFT)"),
        ("07_mula_app_troubleshooting.pdf", "MB-101 | Session expired", "MB-503 | Scheduled maintenance"),
        ("10_mula_complaints_and_contact.pdf", "1 | Customer care agent", "4 | External banking regulator"),
    ],
)
def test_tables_that_cross_a_page_break_stay_in_one_chunk(chunks, name, first_row, last_row):
    holding = _holding(chunks, name, first_row, last_row)
    assert len(holding) == 1, [c.section_path for c in holding]
    assert len(holding[0].pages) == 2


def test_transfer_fee_table_is_whole_with_header_once(chunks):
    (c,) = _holding(chunks, "02_mula_fees_and_charges.pdf", "Transfer type | Amount | Fee")
    assert c.text.count("Transfer type | Amount | Fee") == 1
    for row in [
        "Mula to Mula | Any amount | Free",
        "KES 1,001 to 5,000 | KES 15",
        "KES 5,001 to 20,000 | KES 33",
        "KES 20,001 to 70,000 | KES 55",
        "RTGS to another bank | KES 1,000,000 and above | KES 300",
    ]:
        assert row in c.text
    assert c.section_path == "Schedule of Fees and Charges > 2. Transfers"


def test_multi_line_cells_are_joined_not_interleaved(chunks):
    (c,) = _holding(chunks, "02_mula_fees_and_charges.pdf", "Monthly maintenance")
    assert "KES 150 (waived at KES 20,000 average balance) | KES 500" in c.text


def test_no_table_row_appears_in_two_chunks(chunks):
    # Data rows only: distinct tables may share a header ("Item | Fee" heads two in 02).
    for cs in chunks.values():
        rows = []
        for c in cs:
            for table in (b for b in c.text.split("\n\n") if " | " in b):
                lines = table.splitlines()
                # Skip a leading title row (one non-empty cell), then the column-header row.
                titled = len([x for x in lines[0].split(" | ") if x.strip()]) == 1
                rows.extend(lines[2:] if titled else lines[1:])
        assert len(rows) == len(set(rows))


def test_running_footers_are_dropped(chunks):
    assert not any("(fictional) |" in c.text for cs in chunks.values() for c in cs)


def test_symbol_font_glyphs_are_restored(chunks):
    text = "\n".join(c.text for cs in chunks.values() for c in cs)
    assert "ﬁ" not in text and "(cid:" not in text
    assert "Help → Report a problem" in text
    assert "≈ KES 6,700" in text


def test_a_section_crossing_a_page_break_is_one_chunk(chunks):
    (c,) = _holding(chunks, "01_mula_accounts_and_kyc.pdf", "Download the Mula app")
    assert "Your account is active" in c.text
    assert c.pages == [1, 2] and c.page == 1


# --- splitting rules -------------------------------------------------------------------


def _words(n, tag="w"):
    return " ".join(f"{tag}{i}" for i in range(n))


def test_small_section_is_one_chunk_starting_with_its_heading():
    (c,) = pack_section("Doc > H", "H", [_Para(_words(20), 1)], max_words=500)
    assert c.text.startswith("H\n\n") and c.section_path == "Doc > H"


def test_oversized_section_splits_at_block_boundaries_and_repeats_heading():
    blocks = [_Para(_words(60, "a"), 1), _Para(_words(60, "b"), 1), _Para(_words(60, "c"), 2)]
    out = pack_section("Doc > H", "H", blocks, max_words=130)
    assert len(out) == 2
    assert all(c.text.startswith("H\n\n") for c in out)
    assert "a0" in out[0].text and "b0" in out[0].text and "c0" in out[1].text
    assert out[1].page == 2
    assert all(len(c.text.split()) <= 130 for c in out)


def test_a_table_is_kept_whole_rather_than_shared_with_neighbours():
    table = _Table([["k", "v"]] + [[f"r{i}", "x"] for i in range(10)], [1])
    blocks = [_Para(_words(80), 1), table]
    out = pack_section("Doc > H", "H", blocks, max_words=100)
    holding = [c for c in out if "r0 | x" in c.text]
    assert len(holding) == 1 and "r9 | x" in holding[0].text


def test_a_table_larger_than_max_words_but_embeddable_stays_whole():
    table = _Table([["key", "value"]] + [[f"r{i}", _words(8)] for i in range(12)], [3])
    out = pack_section("Doc > H", "H", [table], max_words=40)
    assert len(out) == 1 and all(f"r{i} |" in out[0].text for i in range(12))


def test_a_table_too_large_to_embed_is_skipped_and_reported_never_split(monkeypatch):
    import rag.chunking as ch
    monkeypatch.setattr(ch, "TABLE_MAX_WORDS", 50)
    table = _Table([["Item", "Fee"]] + [[f"r{i}", _words(8)] for i in range(12)], [2])
    skipped = []
    out = pack_section("Doc > H", "H", [_Para(_words(10), 2), table], max_words=500, skipped=skipped)
    assert all("r0 |" not in c.text for c in out)
    assert len(skipped) == 1 and "NOT ingested" in skipped[0] and "Item | Fee" in skipped[0]


# --- the real document (real_documents/, public Equity Bank (Kenya) tariff guide) ----------

EQUITY = Path(__file__).resolve().parents[1] / "real_documents" / "equity_ke_tariff_guide_2025-02.pdf"


@pytest.fixture(scope="module")
def equity():
    skipped = []
    return chunk_pdf(str(EQUITY), skipped=skipped), skipped


def test_equity_page_frame_is_not_taken_for_a_table(equity):
    chunks, skipped = equity
    # The poster's border was detected as a 2x2 "table" holding the whole page (2,774 words).
    assert max(len(c.text.split()) for c in chunks) < 1000 and skipped == []


def test_equity_headless_document_gets_sections_from_table_titles(equity):
    paths = {c.section_path.split(" > ")[-1] for c in equity[0]}
    for title in ("PERSONAL ACCOUNTS", "DEBIT CARDS", "PESALINK", "MOBILE MONEY WALLET (Telco charges apply)"):
        assert title in paths


def test_equity_business_rows_are_never_under_the_personal_header_alone(equity):
    # Splitting the accounts table by "repeat row 1" put business rows under the personal
    # header. Every chunk that has business-account rows must carry the BUSINESS ACCOUNTS row.
    for c in equity[0]:
        if "INSTITUTION ACCOUNT" in c.text:
            assert "BUSINESS ACCOUNTS" in c.text


def test_equity_document_note_is_kept_in_the_preamble(equity):
    pre = [c for c in equity[0] if " > " not in c.section_path]
    assert pre and "All charges are exclusive of taxes" in pre[0].text


# --- the Mula tariff guide (training_data/02_mula_tariff_guide.pdf, built by corpus/) -------

GUIDE = CORPUS / "02_mula_tariff_guide.pdf"


def test_tariff_guide_preserves_every_old_cell_sentence_and_figure():
    import re
    import pdfplumber
    from rag.chunking import _read_blocks
    new_text = " ".join(" ".join(c.text.split()) for c in chunk_pdf(str(GUIDE)))
    with pdfplumber.open(str(OLD_FEES)) as pdf:
        _, blocks = _read_blocks(pdf)
    cells = {c for k, b in blocks if k == "table" for r in b.rows for c in r if c}
    sentences = [x.strip() for k, b in blocks if k == "para"
                 for x in re.split(r"(?<=[.!?])\s+", b.text) if x.strip()]
    assert [c for c in cells if c not in new_text] == []
    assert [x for x in sentences if " ".join(x.split()) not in new_text] == [
        "Figure 1: Transfer fees by amount and channel."]  # caption of a never-ingested image
    num = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
    old_text = " ".join(c.text for c in chunk_pdf(str(OLD_FEES)))
    assert set(num.findall(new_text)) <= set(num.findall(old_text))


def test_tariff_guide_is_one_page_with_a_section_per_scoped_table():
    import pdfplumber
    with pdfplumber.open(str(GUIDE)) as pdf:
        assert len(pdf.pages) == 1
    cs = chunk_pdf(str(GUIDE))
    assert [c.section_path.split(" > ")[-1] for c in cs[1:]] == [
        "ACCOUNT MAINTENANCE: MULA EVERYDAY, MULA PLUS AND MULA BUSINESS ACCOUNTS ONLY (KES)",
        "SEND MONEY WITHIN KENYA (KES)", "SEND MONEY OUTSIDE KENYA (SWIFT)",
        "TRANSFER LIMITS AND QUOTES (TRANSFERS WITHIN KENYA)", "MULA VISA DEBIT CARDS AND ATMs (KES)",
        "RETAIL LOANS AND OVERDRAFTS (KES)", "FEE REFUNDS (ALL FEES IN THIS GUIDE)"]


def test_tariff_guide_says_it_is_synthetic_in_the_preamble():
    pre = chunk_pdf(str(GUIDE))[0]
    assert " > " not in pre.section_path
    assert "SYNTHETIC TEST CORPUS" in pre.text and "not a published tariff" in pre.text


def test_tariff_guide_draws_nothing_past_the_page_edge():
    # A footer drawn off the page extracts fine but is invisible to a reader of the PDF.
    import pdfplumber
    with pdfplumber.open(str(GUIDE)) as pdf:
        p = pdf.pages[0]
        assert [c["text"] for c in p.chars if c["x1"] > p.width or c["x0"] < 0] == []
