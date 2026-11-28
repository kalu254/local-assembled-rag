"""Builds training_data/02_mula_tariff_guide.pdf from corpus/mula_tariff.py.

Reproducible from source: the PDF is an output of this script, not a binary nobody can
regenerate. Requires reportlab (dev dependency) and, for the arrow glyph in "Help -> Report a
problem", a TrueType font that has U+2192. The default is macOS's Arial Unicode; pass another
with --font / --font-bold.

Layout follows the Equity Bank (Kenya) tariff guide's discipline: one page, every table titled
with its own scope in a spanned first row, the same body size for titles and cells (so the
chunker sees no headings and sections by table title), and a document note in the bottom margin.

Usage: python corpus/build_tariff_guide.py [out.pdf] [--font PATH] [--font-bold PATH]
"""
import argparse
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import mula_tariff as data

BODY = 8
DEFAULT_FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
DEFAULT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
TITLE_FILL = colors.HexColor("#1f4e79")
HEADER_FILL = colors.HexColor("#d9e2f3")


def build(out: Path, font: str, font_bold: str) -> None:
    pdfmetrics.registerFont(TTFont("Body", font))
    pdfmetrics.registerFont(TTFont("Bold", font_bold))
    cell = ParagraphStyle("cell", fontName="Body", fontSize=BODY, leading=BODY + 1.5)
    cell_bold = ParagraphStyle("cellb", parent=cell, fontName="Bold")
    title_cell = ParagraphStyle("title", parent=cell_bold, textColor=colors.white)
    doc_title = ParagraphStyle("doc", fontName="Bold", fontSize=12.5, leading=15)
    body = ParagraphStyle("body", parent=cell, spaceAfter=2)

    width = A4[0] - 30 * mm
    story = [Paragraph(data.TITLE, doc_title), Spacer(1, 4)]
    story += [Paragraph(p, body) for p in data.PREAMBLE]
    story.append(Spacer(1, 6))

    for title, header, rows in data.TABLES:
        ncols = len(header) if header else len(rows[0])
        first = 0.34 if ncols > 2 else 0.30
        col_w = [width * first] + [width * (1 - first) / (ncols - 1)] * (ncols - 1)
        grid = [[Paragraph(title, title_cell)] + [""] * (ncols - 1)]
        if header:
            grid.append([Paragraph(h, cell_bold) for h in header])
        grid += [[Paragraph(c, cell) for c in r] for r in rows]
        style = [
            ("SPAN", (0, 0), (-1, 0)),
            ("BACKGROUND", (0, 0), (-1, 0), TITLE_FILL),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]
        if header:
            style.append(("BACKGROUND", (0, 1), (-1, 1), HEADER_FILL))
        story += [Table(grid, colWidths=col_w, style=TableStyle(style)), Spacer(1, 4)]

    def footer(canvas, _doc):
        # Wrapped to the text width: drawn as one line it ran past the page edge, so the PDF
        # showed a truncated note even though text extraction recovered all of it.
        # Wrap only at the note's own " | " separators, so no phrase is split across lines
        # ("not a published / tariff" was).
        canvas.saveState()
        canvas.setFont("Body", 7)
        lines = []
        for part in data.FOOTER.split(" | "):
            joined = f"{lines[-1]} | {part}" if lines else part
            if lines and pdfmetrics.stringWidth(joined, "Body", 7) <= width:
                lines[-1] = joined
            else:
                lines.append(part)
        if any(pdfmetrics.stringWidth(x, "Body", 7) > width for x in lines):
            raise SystemExit("a footer segment is wider than the page")
        for i, line in enumerate(lines):
            canvas.drawString(15 * mm, (5 + 3.2 * (len(lines) - 1 - i)) * mm, line)
        canvas.restoreState()

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                      topMargin=10 * mm, bottomMargin=14 * mm, title=data.TITLE,
                      author="Synthetic test corpus (not a published tariff)",
                      creator="corpus/build_tariff_guide.py", invariant=1)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    # One page is required: on 2+ pages the note would repeat and be dropped as a running
    # footer, taking the "SYNTHETIC TEST CORPUS" line with it.
    if doc.page != 1:
        out.unlink()
        raise SystemExit(f"layout overflowed to {doc.page} pages; the guide must fit on one")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(Path(__file__).resolve().parents[1]
                                                  / "training_data" / "02_mula_tariff_guide.pdf"))
    ap.add_argument("--font", default=DEFAULT_FONT)
    ap.add_argument("--font-bold", default=DEFAULT_BOLD)
    a = ap.parse_args()
    build(Path(a.out), a.font, a.font_bold)
    print("wrote", a.out)
