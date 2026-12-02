"""The embedding and generation clients, against a mock transport: no model is called."""
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from rag import embeddings, generation

SRC = Path(__file__).resolve().parents[1] / "src"


def _mock(monkeypatch, module, handler):
    seen = []

    def record(request: httpx.Request):
        seen.append((request.url.path, json.loads(request.content)))
        return handler(request)

    client = httpx.Client(base_url="http://ollama.test", transport=httpx.MockTransport(record))
    monkeypatch.setattr(module, "_client", client)
    return seen


def _vectors(n=1, dim=768):
    return lambda req: httpx.Response(200, json={"embeddings": [[0.1] * dim] * n})


def test_query_and_document_use_their_nomic_task_prefixes(monkeypatch):
    seen = _mock(monkeypatch, embeddings, _vectors())
    embeddings.embed_query("what is the fee")
    embeddings.embed_document("Fee table")
    assert [body["input"] for _, body in seen] == [
        ["search_query: what is the fee"],
        ["search_document: Fee table"],
    ]


def test_embed_never_lets_ollama_truncate_silently(monkeypatch):
    seen = _mock(monkeypatch, embeddings, _vectors())
    embeddings.embed_document("x")
    path, body = seen[0]
    assert path == "/api/embed" and body["truncate"] is False


def test_over_long_input_is_an_error_not_a_partial_vector(monkeypatch):
    _mock(monkeypatch, embeddings, lambda r: httpx.Response(
        400, json={"error": "the input length exceeds the context length"}))
    with pytest.raises(httpx.HTTPStatusError):
        embeddings.embed_document("x")


@pytest.mark.parametrize("handler", [_vectors(dim=1536), _vectors(n=0), _vectors(n=2)])
def test_wrong_shape_is_refused_before_it_reaches_the_database(monkeypatch, handler):
    _mock(monkeypatch, embeddings, handler)
    with pytest.raises(RuntimeError, match="expected 1 of 768"):
        embeddings.embed_query("x")


def test_empty_text_is_not_sent(monkeypatch):
    seen = _mock(monkeypatch, embeddings, _vectors())
    assert embeddings.embed_query("   ") == [] and seen == []


def test_generate_posts_one_non_streamed_chat(monkeypatch):
    seen = _mock(monkeypatch, generation, lambda r: httpx.Response(
        200, json={"message": {"role": "assistant", "content": "KES 15."}}))
    msgs = [{"role": "user", "content": "q"}]
    assert generation.generate(msgs) == "KES 15."
    path, body = seen[0]
    assert path == "/api/chat" and body["stream"] is False and body["messages"] == msgs
    assert body["model"] == generation.ANSWER_MODEL
    assert body["options"] == {"temperature": 0.0}


def test_service_and_ingest_never_import_openai():
    # Fresh interpreter: the test process may have imported openai for other reasons.
    code = (
        "import sys; sys.path.insert(0, %r); import os; os.environ['RAG_API_TOKEN'] = 't';"
        "import rag.main, rag.ingest_pdf;"
        "print('openai' in sys.modules)" % str(SRC)
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_the_openai_package_is_not_installed():
    # ADR 0009 enforcement (M7): a reintroduced cloud call fails at import, not at review.
    import importlib.util
    assert importlib.util.find_spec("openai") is None
