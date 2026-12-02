"""Pre-ingest inspection of one PDF. Read-only; calls no model and touches no database.

Reports what the pipeline would actually do with it, before anything is trusted:
  1. fonts and sizes, and what the chunker's heading rule detects (it was tuned on the
     synthetic corpus: bold and larger than body text);
  2. per page: extractable text, tables pdfplumber finds, and embedded images with the share
     of the page they cover. A page that is mostly image with little text is where a fee
     table could vanish: figures are not ingested;
  3. the chunks chunk_pdf would produce;
  4. the scope words the document itself uses (currencies, "domestic", "local",
     "international", country names, account-type words): the signal the hypothesis needs.

Usage: python intake/inspect_pdf.py <file.pdf>
"""
import re
import sys
from collections import Counter

import pdfplumber

from rag.chunking import _read_blocks, chunk_pdf

SCOPE = re.compile(
    r"\b(domestic|local|international|cross[- ]border|foreign|overseas|abroad|"
    r"KES|KSh|Kshs?|USD|US\$|EUR|GBP|UGX|TZS|RWF|currency|"
    r"Kenya|Uganda|Tanzania|Rwanda|Burundi|South Sudan|Ethiopia|"
    r"East Africa|EAC|COMESA|SWIFT|RTGS|EFT|PesaLink|M-?Pesa|Airtel|"
    r"personal|business|corporate|SME|student|junior|teen|youth|joint|premium|"
    r"current account|savings account|tier)\b", re.I)


def main(path):
    with pdfplumber.open(path) as pdf:
        n = len(pdf.pages)
        sizes = Counter(round(c["size"], 1) for p in pdf.pages for c in p.chars)
        fonts = Counter(c["fontname"] for p in pdf.pages for c in p.chars)
        print(f"== {path}\npages {n}, characters {sum(sizes.values())}")
        print("font sizes (top 8):", sizes.most_common(8))
        print("fonts (top 8):", fonts.most_common(8))
        print("\n== per page: words / tables (rows x cols) / images (count, % of page)")
        flags = []
        for i, p in enumerate(pdf.pages, 1):
            words = len((p.extract_text() or "").split())
            tables = [(len(t.extract()), len(t.extract()[0]) if t.extract() else 0) for t in p.find_tables()]
            area = p.width * p.height
            img = [im for im in p.images]
            cover = sum(max(0, (im["x1"] - im["x0"]) * (im["bottom"] - im["top"])) for im in img) / area
            print(f"  p{i:<3} words {words:<5} tables {tables or '-'}  images {len(img)} ({cover:.0%})")
            if cover > 0.25 and words < 150:
                flags.append(f"p{i}: {cover:.0%} image with {words} words: possible image-only table/scan")
            if words == 0:
                flags.append(f"p{i}: no extractable text at all")
        print("\n== FLAGS:", *(flags or ["none"]), sep="\n  ")

        title, blocks = _read_blocks(pdf)
    heads = [b for k, b in blocks if k == "heading"]
    print(f"\n== chunker view: title={title!r}; headings detected {len(heads)}")
    for h in heads[:40]:
        print("  H:", h[:100])
    skipped = []
    chunks = chunk_pdf(path, skipped=skipped)
    print("\n== SKIPPED TABLES (not ingested):", *(skipped or ["none"]), sep="\n  ")
    print(f"\n== chunks {len(chunks)}; with tables {sum(c.has_table for c in chunks)}; "
          f"words min/median/max {sorted(len(c.text.split()) for c in chunks)[0]}/"
          f"{sorted(len(c.text.split()) for c in chunks)[len(chunks)//2]}/"
          f"{max(len(c.text.split()) for c in chunks)}")
    for c in chunks:
        print(f"  [{'T' if c.has_table else ' '}] p{c.pages} {len(c.text.split()):>4}w  {c.section_path[:110]}")

    text = " ".join(c.text for c in chunks)
    hits = Counter(m.group(0).lower() for m in SCOPE.finditer(text))
    print("\n== scope words in the document's own text:", dict(hits.most_common(40)) or "none")


if __name__ == "__main__":
    main(sys.argv[1])
