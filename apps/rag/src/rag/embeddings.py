"""Text embedding through a local Ollama server. Nothing here leaves the machine.

nomic-embed-text is trained with task prefixes: documents and queries are embedded with
different instructions ("search_document: " / "search_query: "), so ingest and /query must
call different functions. Mixing them up degrades retrieval without any error.

truncate=False is deliberate. Ollama's default silently cuts input at the model context
(2048 tokens for nomic-embed-text, measured) and returns a normal-looking vector of the
first part only; with False an over-long chunk is a 400 instead.
"""
import os

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768  # must match vector(768) in infra/initdb/01_init.sql
# Unset means Ollama's default. How long models stay resident is a production setting:
# a model that has unloaded costs the next request a reload (2.59 s measured on the M5).


def _keep_alive(raw: str | None) -> str | int | None:
    """A bare number must go to Ollama as a JSON number: the string "-1" is a 400
    ("missing unit in duration"), measured. Durations with a unit ("30m") stay strings."""
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return raw


KEEP_ALIVE = _keep_alive(os.getenv("OLLAMA_KEEP_ALIVE"))

_QUERY_PREFIX = "search_query: "
_DOCUMENT_PREFIX = "search_document: "

_client = httpx.Client(base_url=OLLAMA_URL, timeout=httpx.Timeout(60.0, connect=5.0))


def _embed(text: str) -> list[float]:
    body = {"model": EMBED_MODEL, "input": [text], "truncate": False}
    if KEEP_ALIVE is not None:
        body["keep_alive"] = KEEP_ALIVE
    resp = _client.post("/api/embed", json=body)
    resp.raise_for_status()
    vectors = resp.json().get("embeddings") or []
    if len(vectors) != 1 or len(vectors[0]) != EMBED_DIM:
        raise RuntimeError(
            f"{EMBED_MODEL} returned {len(vectors)} vector(s) of "
            f"{[len(v) for v in vectors]} dimensions, expected 1 of {EMBED_DIM}"
        )
    return vectors[0]


def embed_query(text: str) -> list[float]:
    text = (text or "").strip()
    return _embed(_QUERY_PREFIX + text) if text else []


def embed_document(text: str) -> list[float]:
    text = (text or "").strip()
    return _embed(_DOCUMENT_PREFIX + text) if text else []
