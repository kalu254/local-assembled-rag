"""A block's `text`: what the customer reads and hears in the first iteration (contract §7).

It uses the row's own words, in the order the tariff gives them, and the host's own sentences
from the skill's `sentences.json`. No template composes a figure: a figure appears only inside a
string the facts service wrote. No template omits a condition.
"""
from typing import Any

from assistant import hooks
from assistant.skill import Skill


def _row_lines(row: dict[str, Any], service: str, s: dict[str, Any]) -> list[str]:
    # A label that only repeats words of the service's own name is not said twice:
    # "Card replacement (lost, stolen or damaged)" needs no "Lost, stolen or damaged" after it.
    label = row.get("label")
    repeats = bool(label) and set(hooks.tokens(label)) <= set(hooks.tokens(service))
    template = s["fee_row"] if label and not repeats else s["fee_row_no_label"]
    lines = [template.format(service=service, label=row.get("label"), fee=row["fee"])]
    lines += [s["fee_condition"].format(condition=condition) for condition in row.get("conditions") or []]
    return lines


def fee(title: str, rows: list[dict[str, Any]], skill: Skill) -> str:
    return "\n".join(line for row in rows for line in _row_lines(row, title, skill.sentences))


def repeatable(said: Any) -> str | None:
    """The customer's words, if the host may say them back: not when they hold a number or a
    currency word. The host's own lines never repeat a figure the customer wrote (FR-R-21)."""
    if not isinstance(said, str) or not said.strip():
        return None
    if any(char.isdigit() for char in said) or hooks.figures_in(said) or hooks.CURRENCY_WORD.search(said):
        return None
    return said


def _names(listed: list[str]) -> list[str]:
    """What is listed, without section headings: a heading in capitals is not a name the customer
    can ask for, and reads badly aloud. The block still carries the whole list."""
    def heading(item: str) -> bool:
        letters = [char for char in item if char.isalpha()]
        return bool(letters) and sum(char.isupper() for char in letters) / len(letters) > 0.8

    return [item for item in listed if not heading(item)]


def not_listed(said: str | None, listed: list[str], skill: Skill) -> str:
    s = skill.sentences
    lines = [s["not_listed"].format(said=said) if said else s["not_listed_nothing_said"]]
    if _names(listed):
        lines.append(s["not_listed_listed"].format(listed=s["list_join"].join(_names(listed))))
    return "\n".join(lines)


def clarify(field: str | None, candidates: list[str], skill: Skill) -> str:
    s = skill.sentences
    if candidates:
        return s["clarify"].format(candidates=s["clarify_join"].join(candidates))
    return s["needs_input"].format(field=s["fields"].get(field or "", s["fields"]["service"]))


def not_available(reason_code: str, reason: str | None, rows: list[dict[str, Any]], skill: Skill) -> str:
    """The owner's sentence where the owner wrote one. Today that is only the cap. For the other
    codes `reason` is null or a heading (contract §11.7), so the host says its own sentence."""
    s = skill.sentences
    own = s["not_available"].get(reason_code, s["not_available"]["_other"])
    lines = [reason if reason_code == "over_cap" and reason else own]
    if rows:
        lines.append(s["not_available_rows"])
        lines += [line for row in rows for line in _row_lines(row, row.get("service", ""), s)]
    return "\n".join(lines)
