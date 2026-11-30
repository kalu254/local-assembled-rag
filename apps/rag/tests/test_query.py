"""/query behaviour around the minimum-similarity cut-off.

Refusal is asserted structurally (no hits, generator never called), never by matching the
answer text: real fabrications differ run to run, and the refusal wording is a placeholder.
"""
import logging

import pytest

from tests.conftest import AUTH, figure_hit, text_hit

from rag import main


@pytest.fixture(autouse=True)
def floor_040(monkeypatch):
    """These tests are about behaviour relative to a floor, written against 0.40. The
    shipped default is checked separately in test_floor_default.py."""
    monkeypatch.setattr(main, "MIN_SCORE", 0.40)


def post(api, headers=AUTH, **body):
    return api.post("/query", json={"query": "q", **body}, headers=headers)


# --- cut-off --------------------------------------------------------------------------


def test_below_threshold_refuses_without_calling_generator(api, stub):
    # The business-loan case: best hit 0.368, which was answered with invented terms.
    fake = stub(text=[text_hit(0.368)], figures=[figure_hit(0.33)])
    r = post(api)
    assert r.status_code == 200
    body = r.json()
    assert body["text_hits"] == [] and body["figure_hits"] == []
    assert body["answer"]
    assert fake.calls == []


def test_figure_below_threshold_is_also_refused(api, stub):
    fake = stub(text=[], figures=[figure_hit(0.39)])
    body = post(api).json()
    assert body["figure_hits"] == [] and body["text_hits"] == []
    assert fake.calls == []


def test_no_candidates_at_all_refuses(api, stub):
    fake = stub(text=[], figures=[])
    body = post(api).json()
    assert body["text_hits"] == [] and body["figure_hits"] == []
    assert fake.calls == []


def test_above_threshold_answers(api, stub):
    # The KYC Tier 2 case: 0.451, answered correctly.
    fake = stub(text=[text_hit(0.451)])
    body = post(api).json()
    assert len(body["text_hits"]) == 1
    assert body["figure_hits"] == []
    assert len(fake.calls) == 1


def test_exactly_at_threshold_answers(api, stub):
    fake = stub(text=[text_hit(main.MIN_SCORE)])
    assert len(post(api).json()["text_hits"]) == 1
    assert len(fake.calls) == 1


# --- single source ---------------------------------------------------------------------


def test_returns_only_the_single_best_hit_across_kinds(api, stub):
    stub(text=[text_hit(0.45)], figures=[figure_hit(0.52)])
    body = post(api).json()
    assert body["text_hits"] == []
    assert [h["figure_id"] for h in body["figure_hits"]] == ["f1"]


def test_want_figures_false_never_returns_a_figure(api, stub):
    stub(text=[text_hit(0.45)], figures=[figure_hit(0.9)])
    body = post(api, want_figures=False).json()
    assert body["figure_hits"] == []
    assert len(body["text_hits"]) == 1


def test_generator_reads_only_the_cited_hit(api, stub):
    fake = stub(text=[text_hit(0.45, text="ONLY THIS SNIPPET")], figures=[figure_hit(0.41)])
    post(api)
    prompt = fake.calls[0][-1]["content"]
    assert "ONLY THIS SNIPPET" in prompt
    assert "A debit card." not in prompt


def test_scores_never_go_over_the_wire_and_title_does(api, stub):
    stub(text=[text_hit(0.45)])
    hit = post(api).json()["text_hits"][0]
    assert "score" not in hit
    assert hit["title"] == "02_mula_fees_and_charges.pdf"


# --- citation markers ------------------------------------------------------------------


def test_prompt_carries_no_doc_id_to_copy(api, stub):
    fake = stub(text=[text_hit(0.45)])
    post(api)
    assert "d-text" not in fake.calls[0][-1]["content"]


def test_markers_the_model_still_emits_are_stripped(api, stub):
    stub(
        text=[text_hit(0.45)],
        reply="The fee is KES 50 [doc:4c623de9-0000-4000-8000-000000000000 p:2]. Done [doc:x].",
    )
    answer = post(api).json()["answer"]
    assert "[doc:" not in answer
    assert answer == "The fee is KES 50. Done."


# --- logging ---------------------------------------------------------------------------


def test_logs_correlation_doc_and_score_but_never_the_question(api, stub, caplog):
    stub(text=[text_hit(0.45)])
    secret = "why was my transfer to my landlord declined"
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        api.post(
            "/query",
            json={"query": secret},
            headers={**AUTH, "X-Correlation-Id": "abc-123"},
        )
    line = caplog.text
    assert "correlation_id=abc-123" in line
    assert "doc_id=d-text" in line and "score=0.450" in line
    assert secret not in line and "landlord" not in line


def test_refusal_is_logged_with_the_rejected_score(api, stub, caplog):
    stub(text=[text_hit(0.368)])
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        post(api)
    assert "outcome=refused" in caplog.text and "score=0.368" in caplog.text


def test_missing_or_malformed_correlation_id_logs_dash(api, stub, caplog):
    stub(text=[text_hit(0.45)])
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        post(api)
        post(api, headers={**AUTH, "X-Correlation-Id": "bad id\ninjected=1"})
        post(api, headers={**AUTH, "X-Correlation-Id": "a" * 65})
    assert caplog.text.count("correlation_id=- ") == 3
    assert "injected" not in caplog.text


def test_log_carries_the_hit_id_so_scores_join_to_what_was_retrieved(api, stub, caplog):
    stub(text=[text_hit(0.45, chunk_id="chunk-7")])
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        post(api)
    assert "hit_id=chunk-7" in caplog.text


def test_refusal_log_carries_hit_id_and_three_decimal_floor(api, stub, caplog, monkeypatch):
    monkeypatch.setattr(main, "MIN_SCORE", 0.746)
    stub(figures=[figure_hit(0.7, figure_id="fig-3")])
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        post(api)
    assert "outcome=refused" in caplog.text and "hit_id=fig-3" in caplog.text
    assert "min_score=0.746" in caplog.text


def test_refusal_wording_is_given_verbatim_not_paraphrasable():
    # "say you don't know" was echoed back as "You don't know." (M4 calibration).
    assert "say you don't know" not in main.SYSTEM_PROMPT
    assert '"I don\'t know."' in main.SYSTEM_PROMPT


# --- Route A: entity check -----------------------------------------------------------


def test_entity_check_refuses_absent_entity_without_calling_generator(api, stub, caplog, monkeypatch):
    monkeypatch.setattr(main, "ENTITY_CHECK", True)
    fake = stub(text=[text_hit(0.75, text="Mula Quick Loan details", section_path="Loans")])
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        r = post(api, query="Can I apply for a mortgage?")
    assert r.status_code == 200
    body = r.json()
    assert body["text_hits"] == [] and body["figure_hits"] == []
    assert fake.calls == []
    assert "outcome=refused reason=entity_absence" in caplog.text
    assert "missing_entities=mortgage" in caplog.text


def test_entity_check_passes_when_entity_present(api, stub, monkeypatch):
    monkeypatch.setattr(main, "ENTITY_CHECK", True)
    fake = stub(text=[text_hit(0.75, text="Mula Quick Loan limit is 150,000", section_path="Loans")])
    r = post(api, query="What is the limit for a Quick Loan?")
    assert r.status_code == 200
    body = r.json()
    assert len(body["text_hits"]) == 1
    assert len(fake.calls) == 1

