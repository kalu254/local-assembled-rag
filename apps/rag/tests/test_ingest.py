"""Ingest writes a document and its chunks together, or not at all. No database needed."""
from contextlib import contextmanager
from pathlib import Path

import pytest

from rag import embeddings, ingest_pdf

FEES = str(Path(__file__).resolve().parents[1] / "training_data" / "02_mula_fees_and_charges.pdf")


class FakeDB:
    def __init__(self):
        self.executed = []

    @contextmanager
    def conn(self):
        db = self

        class Cur:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, params):
                db.executed.append(sql.split()[2])  # table name

        class Conn:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def cursor(self):
                return Cur()

        yield Conn()


@pytest.fixture
def db(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(ingest_pdf, "get_conn", lambda: fake.conn().__enter__())
    return fake


def test_a_failed_embedding_writes_nothing(db, monkeypatch):
    calls = {"n": 0}

    def flaky(text):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("embedder down")
        return [0.0] * 768

    monkeypatch.setattr(ingest_pdf, "embed_document", flaky)
    with pytest.raises(RuntimeError):
        ingest_pdf.ingest_pdf(FEES)
    assert db.executed == []


def test_success_writes_the_document_then_every_chunk(db, monkeypatch):
    monkeypatch.setattr(ingest_pdf, "embed_document", lambda t: [0.0] * 768)
    ingest_pdf.ingest_pdf(FEES)
    assert db.executed[0] == "documents(doc_id,"
    assert db.executed[1:] == ["chunks(chunk_id,"] * 6


@pytest.mark.parametrize("raw, sent", [(None, None), ("", None), ("-1", -1), ("0", 0),
                                       ("30m", "30m"), ("-1m", "-1m")])
def test_keep_alive_numbers_are_sent_as_numbers(raw, sent):
    # Ollama answers the string "-1" with 400 "missing unit in duration" (measured).
    assert embeddings._keep_alive(raw) == sent


def test_ingest_refuses_the_demo_control_database(monkeypatch):
    class Conn:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get_dsn_parameters(self): return {"port": "5433"}
    monkeypatch.setattr(ingest_pdf, "get_conn", lambda: Conn())
    with pytest.raises(SystemExit, match="control database"):
        ingest_pdf._refuse_demo_database()


def test_ingest_accepts_this_projects_database(monkeypatch):
    class Conn:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get_dsn_parameters(self): return {"port": "5434"}
    monkeypatch.setattr(ingest_pdf, "get_conn", lambda: Conn())
    ingest_pdf._refuse_demo_database()
