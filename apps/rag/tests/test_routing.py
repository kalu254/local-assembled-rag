"""Table-aware routing (eval/ROUTING.md) and the has_table signal."""
import subprocess
import sys
from pathlib import Path

import pytest

from rag import main
from rag.chunking import chunk_pdf
from tests.conftest import AUTH, text_hit

CORPUS = Path(__file__).resolve().parents[1] / "training_data"
SRC = Path(__file__).resolve().parents[1] / "src"


@pytest.fixture
def cfg(monkeypatch):
    def _set(routing, k=4, floor=0.62):
        monkeypatch.setattr(main, "SOURCE_ROUTING", routing)
        monkeypatch.setattr(main, "MAX_SOURCES", k)
        monkeypatch.setattr(main, "MIN_SCORE", floor)
    return _set


def ids(body):
    return [h["chunk_id"] for h in body["text_hits"]]


def hits(*tables):
    return [text_hit(0.8 - i / 100, chunk_id=f"c{i}", has_table=t) for i, t in enumerate(tables)]


def ask(api):
    return api.post("/query", json={"query": "q"}, headers=AUTH).json()


def test_best_table_routes_only_when_the_best_hit_has_a_table(api, stub, cfg):
    cfg("best_table")
    stub(text=hits(True, False, False))
    assert ids(ask(api)) == ["c0"]
    stub(text=hits(False, True, False))
    assert ids(ask(api)) == ["c0", "c1", "c2"]


def test_any_table_routes_when_any_candidate_has_a_table(api, stub, cfg):
    cfg("any_table")
    stub(text=hits(False, False, True))
    assert ids(ask(api)) == ["c0"]
    stub(text=hits(False, False, False))
    assert ids(ask(api)) == ["c0", "c1", "c2"]


def test_none_never_routes(api, stub, cfg):
    cfg("none")
    stub(text=hits(True, True))
    assert ids(ask(api)) == ["c0", "c1"]


def test_routed_source_set_is_still_exactly_what_was_shown(api, stub, cfg):
    cfg("best_table")
    fake = stub(text=hits(True, False))
    body = ask(api)
    prompt = fake.calls[0][-1]["content"]
    assert ids(body) == ["c0"] and "SOURCE 1 of 1" in prompt and "SOURCE 2" not in prompt


def test_has_table_never_goes_over_the_wire(api, stub, cfg):
    cfg("best_table")
    stub(text=hits(True))
    assert all("has_table" not in h and "score" not in h for h in ask(api)["text_hits"])


def test_an_unknown_routing_value_refuses_to_start():
    code = ("import sys,os; sys.path.insert(0,%r); os.environ.update(RAG_API_TOKEN='t', "
            "RAG_SOURCE_ROUTING='sometimes'); import rag.main" % str(SRC))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode != 0 and "RAG_SOURCE_ROUTING" in r.stderr


def test_chunker_flags_table_chunks_and_only_those():
    for pdf in sorted(CORPUS.glob("*.pdf")):
        for c in chunk_pdf(str(pdf)):
            assert c.has_table == any(
                len(b.splitlines()) > 1 and all(" | " in l for l in b.splitlines())
                for b in c.text.split("\n\n")), c.section_path
    guide = {c.section_path.split(" > ")[-1]: c.has_table for c in chunk_pdf(str(CORPUS / "02_mula_tariff_guide.pdf"))}
    assert guide["SEND MONEY WITHIN KENYA (KES)"] is True
    assert guide["MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE"] is False  # preamble
