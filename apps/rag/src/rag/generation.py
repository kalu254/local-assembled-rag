"""Answer generation through a local Ollama server. Nothing here leaves the machine."""
import os

import httpx

from .embeddings import KEEP_ALIVE, OLLAMA_URL

ANSWER_MODEL = os.getenv("ANSWER_MODEL", "qwen2.5")
# Pinned so that per-question comparisons (M5) are evidence rather than sampling noise.
TEMPERATURE = float(os.getenv("ANSWER_TEMPERATURE", "0"))

_client = httpx.Client(base_url=OLLAMA_URL, timeout=httpx.Timeout(120.0, connect=5.0))


def generate(messages: list[dict]) -> str:
    """One non-streamed chat completion at a pinned temperature."""
    body = {
        "model": ANSWER_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": TEMPERATURE},
    }
    if KEEP_ALIVE is not None:
        body["keep_alive"] = KEEP_ALIVE
    resp = _client.post("/api/chat", json=body)
    resp.raise_for_status()
    return resp.json()["message"]["content"] or ""
