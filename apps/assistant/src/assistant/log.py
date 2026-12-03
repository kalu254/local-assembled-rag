"""The only place a log line is formatted (FR-R-26, contract §8).

A line may carry: a correlation id, a profile's name, a typed outcome or a reason code, row ids,
counts and milliseconds. It never carries the question, a tool argument, a `said` value, the
model's prose or a token. That is enforced by shape: every field is a number, an id checked
against a pattern, or one of a fixed set of words.
"""
import logging
import re
from typing import Any

log = logging.getLogger("assistant")

# httpx2 logs each request's URL at INFO. The SDK's client logs every message it sends at DEBUG,
# arguments included. The SDK's Host and Origin check logs a refused header's value. All three
# are held (apps/tools/NOTES.md; plan.md, "The door").
_HELD = {"httpx2": logging.WARNING, "httpcore2": logging.WARNING, "httpx": logging.WARNING,
         "httpcore": logging.WARNING, "mcp": logging.INFO, "mcp.server.transport_security": logging.ERROR}

_CORRELATION_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_CODE = re.compile(r"^[a-z_]{1,40}$")
_ROW_ID = re.compile(r"^[A-Za-z0-9._/-]{1,120}$")
_OUTCOMES = frozenset({"answered", "clarify", "not_available", "not_listed", "refused", "handoff"})
_BOUNDS = frozenset({"model_calls", "tool_calls", "seconds"})
_ENDED = frozenset({"repeated_lookup"})


def configure() -> None:
    for name, level in _HELD.items():
        logging.getLogger(name).setLevel(level)
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)


def correlation_id(raw: str | None) -> str:
    return raw if raw and _CORRELATION_ID.match(raw) else "-"


def _int(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _row_ids(events: list[dict[str, Any]]) -> list[str]:
    ids = [row.get("id") for event in events if event.get("type") == "block"
           for row in event["block"].get("rows", []) if isinstance(row, dict)]
    return [i for i in ids if isinstance(i, str) and _ROW_ID.match(i)]


def turn(*, correlation: str, profile: str, events: list[dict[str, Any]]) -> None:
    """One line for a turn, from the events it produced. Nothing is read from an event but its
    type, its outcome or reason code, its row ids and its counts."""
    last = events[-1] if events else {}
    profile = profile if re.fullmatch(r"[a-z-]{1,40}", profile or "") else "-"
    if last.get("type") == "failed":
        reason = last.get("reason")
        log.info("turn failed correlation_id=%s profile=%s reason=%s", correlation_id(correlation), profile,
                 reason if isinstance(reason, str) and _CODE.match(reason) else "-")
        return
    stats = last.get("stats", {}) if last.get("type") == "completed" else {}
    outcome = last.get("outcome")
    rows = _row_ids(events)
    dropped = stats.get("args_dropped")
    log.info(
        "turn correlation_id=%s profile=%s outcome=%s model_calls=%d tool_calls=%d blocks=%d rows=%d row_ids=%s "
        "args_dropped=%d calls_dropped=%d model_sentences=%d sentence_figure=%d price_words=%d bound=%s ended=%s "
        "prompt_tokens=%d completion_tokens=%d ms=%d",
        correlation_id(correlation), profile, outcome if outcome in _OUTCOMES else "-",
        _int(stats.get("model_calls")), _int(stats.get("tool_calls")),
        sum(1 for event in events if event.get("type") == "block"), len(rows), ",".join(rows) or "-",
        (len(dropped) if isinstance(dropped, list) else 0) + _int(stats.get("args_dropped_unlisted")),
        _int(stats.get("calls_dropped")), _int(stats.get("model_sentences")),
        int(stats.get("model_sentence_figure") is True),
        len(stats.get("price_words")) if isinstance(stats.get("price_words"), list) else 0,
        stats.get("bound") if stats.get("bound") in _BOUNDS else "-",
        stats.get("ended") if stats.get("ended") in _ENDED else "-",
        _int(stats.get("prompt_tokens")), _int(stats.get("completion_tokens")), _int(stats.get("ms")),
    )


def refused_request(*, correlation: str, reason: str) -> None:
    log.info("request refused correlation_id=%s reason=%s", correlation_id(correlation),
             reason if _CODE.match(reason) else "-")
