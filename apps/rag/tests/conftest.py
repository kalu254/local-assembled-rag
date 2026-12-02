import os
import sys
from pathlib import Path

import pytest

# Set before rag.main is imported: it reads RAG_API_TOKEN at import time, and load_dotenv()
# does not override variables that are already set, so the real .env never leaks in.
os.environ["RAG_API_TOKEN"] = "test-token"
os.environ.pop("RAG_MIN_SCORE", None)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from rag import main  # noqa: E402

AUTH = {"Authorization": "Bearer test-token"}


class FakeGenerator:
    """Stands in for rag.generation.generate and records whether it was called."""

    def __init__(self, reply: str = "An answer."):
        self.reply = reply
        self.calls: list[list[dict]] = []

    def __call__(self, messages):
        self.calls.append(messages)
        return self.reply


def text_hit(score: float, **over) -> dict:
    return {
        "chunk_id": "c1", "doc_id": "d-text", "title": "02_mula_fees_and_charges.pdf",
        "page": 2, "section_path": None, "text": "Monthly fee is KES 50.", "score": score,
        **over,
    }


def figure_hit(score: float, **over) -> dict:
    return {
        "figure_id": "f1", "doc_id": "d-fig", "title": "04_mula_cards_guide.pdf",
        "page": 1, "caption_dense": "A debit card.", "thumb_uri": "/thumbs/f1.png",
        "score": score, **over,
    }


@pytest.fixture
def stub(monkeypatch):
    """Stubs embedding, retrieval and the generator. Call it with the hits to return."""

    def _stub(text=(), figures=(), reply="An answer."):
        fake = FakeGenerator(reply)
        monkeypatch.setattr(main, "embed_query", lambda q: [0.0])
        monkeypatch.setattr(main, "search_text", lambda v, k=1: list(text)[:k])
        monkeypatch.setattr(main, "search_figures", lambda v, k=1: list(figures)[:k])
        monkeypatch.setattr(main, "generate", fake)
        return fake

    return _stub


@pytest.fixture
def api():
    return TestClient(main.app)
