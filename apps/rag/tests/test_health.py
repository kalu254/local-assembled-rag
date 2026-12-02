"""/health says what is being served: the commit, and every setting that changes an answer.

FR-R-02. It is unauthenticated and on loopback, so it must never carry a secret: the API
token and the database password are checked for by value.
"""
import re

from rag import main


def test_health_reports_the_commit(api):
    body = api.get("/health").json()
    assert body["ok"] is True
    assert body["service"] == "rag"
    # A git object name, or "unknown" where the service runs outside a checkout.
    assert body["commit"] == "unknown" or re.fullmatch(r"[0-9a-f]{12}", body["commit"])
    assert body["dirty"] in (True, False, None)


def test_health_commit_comes_from_the_environment_when_given(monkeypatch):
    monkeypatch.setenv("RAG_COMMIT", "0123456789abcdef")
    assert main._served_commit() == ("0123456789ab", None)


def test_health_reports_the_settings_that_change_answers(api, monkeypatch):
    monkeypatch.setattr(main, "MIN_SCORE", 0.55)
    monkeypatch.setattr(main, "MAX_SOURCES", 4)
    monkeypatch.setattr(main, "SOURCE_ROUTING", "best_table")
    monkeypatch.setattr(main, "ENTITY_CHECK", True)
    monkeypatch.setattr(main, "ENTITY_CHECK_ALLOW_ALIASES", False)
    settings = api.get("/health").json()["settings"]
    assert settings["min_score"] == 0.55
    assert settings["max_sources"] == 4
    assert settings["source_routing"] == "best_table"
    assert settings["entity_check"] is True
    assert settings["entity_check_allow_aliases"] is False
    assert settings["embed_model"] == main.EMBED_MODEL
    assert settings["answer_model"] == main.ANSWER_MODEL
    assert settings["answer_temperature"] == main.TEMPERATURE
    assert settings["refusal_answer_is_default"] in (True, False)


def test_health_names_the_database_without_its_credentials(monkeypatch):
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://rag:s3cr3t-pw@127.0.0.1:5434/ragdb")
    assert main._database_name() == "127.0.0.1:5434/ragdb"
    monkeypatch.setattr(main, "DATABASE_URL", None)
    assert main._database_name() is None


def test_health_carries_no_secret(api, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://rag:s3cr3t-pw@127.0.0.1:5434/ragdb")
    text = api.get("/health").text
    assert "test-token" not in text
    assert "s3cr3t-pw" not in text
    assert "postgresql://" not in text
