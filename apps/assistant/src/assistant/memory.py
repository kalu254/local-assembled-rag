"""What of the conversation the model is shown (FR-R-22, FR-R-23).

Only `user` messages are the customer's words, in both arrangements: the words-said check reads
nothing else, and no figure is taken from anything else.

- **B**, the target: the model is shown the customer's messages and nothing more. The host
  rebuilds everything from them each turn.
- **A**: the model is also shown the assistant's earlier answers, as the channel sent them back.

In both, what came before is given as context inside one message, and the customer's new
message is set apart as the one to look up. The two sentences that say so are the profile's
(FR-R-18): this module arranges the messages and holds no sentence the model is shown.

The host stores nothing between turns in either. Within a turn, a tool's result is shown to the
model in both, when the model is asked again.
"""
from typing import Any

from assistant.skill import Profile


def said(messages: list[dict[str, Any]]) -> list[str]:
    """The customer's own words, oldest first."""
    return [m["content"] for m in messages if m.get("role") == "user"]


def conversation(messages: list[dict[str, Any]], profile: Profile, arrangement: str,
                 max_messages: int) -> list[dict[str, str]]:
    """What the model is shown: one message, with the customer's new message set apart from what
    came before it.

    Shown several messages in a row, the model looked up the earlier questions again, or the
    earlier one in place of the new one (measured on scenario 12, 2 December 2026). So the earlier
    part is given as context, and the new message is named as the one to act on. The user kept
    this on 3 December 2026.
    """
    kept = [m for m in messages if m.get("role") == "user" or (arrangement == "A" and m.get("role") == "assistant")]
    kept = kept[-max_messages:]
    *before, last = kept
    if not before:
        return [{"role": "user", "content": last["content"]}]
    who = {"user": "Customer", "assistant": "Assistant"}
    lines = [profile.earlier, *(f"- {who[m['role']]}: {m['content']}" for m in before), "", profile.latest,
             last["content"]]
    return [{"role": "user", "content": "\n".join(lines)}]
