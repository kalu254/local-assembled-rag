"""Multi-source /query. The contract: the response returns exactly the sources the generator
was shown, in the order shown, and nothing else was available to it."""
import re

import pytest

from rag import main
from tests.conftest import AUTH, figure_hit, text_hit


@pytest.fixture
def k(monkeypatch):
    def _set(n, floor=0.62):
        monkeypatch.setattr(main, "MAX_SOURCES", n)
        monkeypatch.setattr(main, "MIN_SCORE", floor)
    return _set


def post(api, **body):
    return api.post("/query", json={"query": "q", **body}, headers=AUTH).json()


def shown(fake):
    """The source ids and section labels in the packed prompt, in order."""
    prompt = fake.calls[0][-1]["content"]
    return re.findall(r"=== SOURCE (\d+) of (\d+): (.+?) \(page \d+\) ===", prompt), prompt


def returned(body):
    return [h.get("chunk_id") or h.get("figure_id") for h in body["text_hits"] + body["figure_hits"]]


def test_returned_sources_are_exactly_the_shown_sources_in_order(api, stub, k):
    k(4)
    hits = [text_hit(0.80, chunk_id=f"c{i}", section_path=f"S{i}", text=f"body {i}") for i in range(4)]
    fake = stub(text=hits)
    body = post(api)
    fences, prompt = shown(fake)
    assert [label for _, _, label in fences] == ["S0", "S1", "S2", "S3"]
    assert returned(body) == ["c0", "c1", "c2", "c3"]
    assert all(f"body {i}" in prompt for i in range(4))


def test_extra_sources_below_the_floor_are_neither_shown_nor_returned(api, stub, k):
    k(4)
    fake = stub(text=[text_hit(0.80, chunk_id="a", section_path="A", text="KEEP"),
                      text_hit(0.70, chunk_id="b", section_path="B"),
                      text_hit(0.61, chunk_id="c", section_path="C", text="DROPPED")])
    body = post(api)
    fences, prompt = shown(fake)
    assert [label for _, _, label in fences] == ["A", "B"] and "DROPPED" not in prompt
    assert returned(body) == ["a", "b"]
    assert all(n == "2" for _, n, _ in fences)


def test_query_is_gated_on_the_best_hit(api, stub, k):
    k(4)
    fake = stub(text=[text_hit(0.61), text_hit(0.60)])
    body = post(api)
    assert body["text_hits"] == [] and fake.calls == []


def test_sources_are_ranked_across_text_and_figures_and_capped_at_k(api, stub, k):
    k(2)
    fake = stub(text=[text_hit(0.70, chunk_id="t1"), text_hit(0.65, chunk_id="t2")],
                figures=[figure_hit(0.90, figure_id="f1")])
    body = post(api)
    assert body["figure_hits"][0]["figure_id"] == "f1" and [h["chunk_id"] for h in body["text_hits"]] == ["t1"]
    fences, _ = shown(fake)
    assert len(fences) == 2


def test_each_source_is_fenced_and_closed(api, stub, k):
    k(3)
    fake = stub(text=[text_hit(0.8, chunk_id=f"c{i}") for i in range(3)])
    post(api)
    prompt = fake.calls[0][-1]["content"]
    for i in (1, 2, 3):
        assert prompt.count(f"=== SOURCE {i} of 3:") == 1 and prompt.count(f"=== END SOURCE {i} ===") == 1


def test_default_is_one_source_so_the_response_shape_is_unchanged(api, stub, monkeypatch):
    monkeypatch.setattr(main, "MIN_SCORE", 0.62)
    assert main.MAX_SOURCES == 1
    stub(text=[text_hit(0.8, chunk_id="a"), text_hit(0.79, chunk_id="b")])
    assert returned(post(api)) == ["a"]


def test_request_k_cannot_widen_the_context(api, stub, k):
    k(1)
    fake = stub(text=[text_hit(0.8, chunk_id="a"), text_hit(0.79, chunk_id="b")])
    assert returned(post(api, k=10)) == ["a"]
    assert len(shown(fake)[0]) == 1
