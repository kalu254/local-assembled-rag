"""What of the conversation the model is shown (FR-R-22, FR-R-23).

Only `user` messages are the customer's words, in both arrangements: the words-said check reads
nothing else, and no figure is taken from anything else.

- **B**, the target: the model is shown the customer's messages and nothing more. The host
  rebuilds everything from them each turn.
- **A**: the model is also shown the assistant's earlier answers, as the channel sent them back.

The host stores nothing between turns in either. Within a turn, a tool's result is shown to the
model in both, when the model is asked again.
"""
from typing import Any


def said(messages: list[dict[str, Any]]) -> list[str]:
    """The customer's own words, oldest first."""
    return [m["content"] for m in messages if m.get("role") == "user"]


def conversation(messages: list[dict[str, Any]], arrangement: str, max_messages: int) -> list[dict[str, str]]:
    kept = [m for m in messages if m.get("role") == "user" or (arrangement == "A" and m.get("role") == "assistant")]
    return [{"role": m["role"], "content": m["content"]} for m in kept[-max_messages:]]
