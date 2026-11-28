"""The second-person refusal echo is normalised after the model, exact match only."""
import logging

import pytest

from rag import main
from rag.context import CANONICAL_REFUSAL, normalise_refusal_echo
from tests.conftest import AUTH, text_hit


@pytest.mark.parametrize("echo", ["You don't know.", "You don't know", "you do not know.",
                                  "  You don't know.  "])
def test_whole_answer_echo_becomes_the_canonical_refusal(echo):
    assert normalise_refusal_echo(echo) == (CANONICAL_REFUSAL, True)


@pytest.mark.parametrize("answer", [
    "I don't know.",
    # Seen in M4 (C-R13): more than the echo, so it is left exactly as written.
    "You don't know. The snippet provided does not contain information about M-Pesa fees.",
    "If you don't know your PIN, reset it in the app.",
    "The fee is KES 15.",
])
def test_anything_else_is_left_untouched(answer):
    assert normalise_refusal_echo(answer) == (answer, False)


def test_query_normalises_and_logs_when_it_fires(api, stub, caplog, monkeypatch):
    monkeypatch.setattr(main, "MIN_SCORE", 0.40)
    stub(text=[text_hit(0.7)], reply="You don't know.")
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        r = api.post("/query", json={"query": "q"}, headers={**AUTH, "X-Correlation-Id": "c-1"})
    assert r.json()["answer"] == CANONICAL_REFUSAL
    assert "correlation_id=c-1 refusal_echo_normalised=1" in caplog.text


def test_query_does_not_log_normalisation_when_it_does_not_fire(api, stub, caplog, monkeypatch):
    monkeypatch.setattr(main, "MIN_SCORE", 0.40)
    stub(text=[text_hit(0.7)], reply="The fee is KES 15.")
    with caplog.at_level(logging.INFO, logger="rag.retrieval"):
        api.post("/query", json={"query": "q"}, headers=AUTH)
    assert "refusal_echo_normalised" not in caplog.text
