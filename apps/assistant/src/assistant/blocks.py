"""A block is built by code from a tool result of this turn and from nothing else (FR-R-20).

The four frozen types of the contract's §7 that a fee lookup can give: `fee`, `not_listed`,
`not_available`, `clarify`. A `needs_input` result is sent as a `clarify` block with no
candidates and the missing field.
"""
from typing import Any

from assistant import render
from assistant.skill import Skill


class BadResult(Exception):
    """A tool result that is not one of the typed outcomes, or lacks what its outcome carries."""


def _row(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": row["id"], "label": row.get("label"), "fee": row["fee"],
            "figures": row.get("figures") or [], "conditions": row.get("conditions") or []}


def _asked(arguments: dict[str, Any], skill: Skill) -> dict[str, Any]:
    """The values asked about, after the words-said check. The amount is the customer's own
    number, typed as money; the scale is the currency's and comes from the skill's settings."""
    amount = arguments.get("amount_kes")
    return {
        "amount": None if amount is None else {"currency": skill.currency, "minor": amount * skill.minor_units},
        "account_type": arguments.get("account_type"),
        "provider": arguments.get("provider"),
        "country": arguments.get("country"),
    }


def build(result: dict[str, Any], arguments: dict[str, Any], skill: Skill) -> list[dict[str, Any]]:
    try:
        outcome = result["outcome"]
        if outcome == "ok":
            return _fee_blocks(result["rows"], arguments, skill)
        # `said` is the customer's own words. It is given back only when it holds no number and no
        # currency word: the host never repeats a figure the customer wrote (FR-R-21).
        said = render.repeatable(result.get("said"))
        if outcome == "not_listed":
            listed = list(result.get("listed") or [])
            return [{"type": "not_listed", "field": result.get("field"), "said": said,
                     "listed": listed, "text": render.not_listed(said, listed, skill)}]
        if outcome == "clarify":
            candidates = list(result.get("candidates") or [])
            return [{"type": "clarify", "field": result.get("field"), "said": said,
                     "candidates": candidates, "text": render.clarify(result.get("field"), candidates, skill)}]
        if outcome == "needs_input":
            return [{"type": "clarify", "field": name, "said": None, "candidates": [],
                     "text": render.clarify(name, [], skill)} for name in result["fields"]]
        if outcome == "not_available":
            rows = list(result.get("rows") or [])
            return [{"type": "not_available", "reason_code": result["reason_code"], "reason": result.get("reason"),
                     "rows": [_row(row) for row in rows],
                     "text": render.not_available(result["reason_code"], result.get("reason"), rows, skill)}]
    except (KeyError, TypeError, AttributeError) as exc:
        raise BadResult(str(type(exc).__name__)) from exc
    raise BadResult("outcome")


def _fee_blocks(rows: list[dict[str, Any]], arguments: dict[str, Any], skill: Skill) -> list[dict[str, Any]]:
    """One block for each service and source the rows come from, in the order they were given.
    A block has one title and one source, and rows of two services must not share either."""
    if not rows:
        raise BadResult("rows")
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        source = row.get("source") or {}
        groups.setdefault((row["service"], source.get("title", ""), row.get("section", "")), []).append(row)
    blocks = []
    for (service, title, section), group in groups.items():
        blocks.append({
            "type": "fee", "title": service, "asked": _asked(arguments, skill),
            "rows": [_row(row) for row in group],
            "source": {"title": title, "section": section, "effective_from": group[0].get("effective_from")},
            "text": render.fee(service, group, skill),
        })
    return blocks


def outcome_of(result: dict[str, Any]) -> str:
    """The turn outcome a tool result contributes (contract §5)."""
    return {"ok": "answered", "clarify": "clarify", "needs_input": "clarify",
            "not_available": "not_available", "not_listed": "not_listed"}[result["outcome"]]
