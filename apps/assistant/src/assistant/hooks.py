"""The hooks: what the model asked for, and what it wrote, checked by code.

Before a lookup (FR-R-19): an argument stays only if it is in the tool's listed schema and the
customer said it. Every naming word of a string must be in the customer's own messages of this
conversation; a number must equal one the customer wrote. What fails is dropped, and the call
goes ahead without it.

Before the reply (FR-R-21, ADR 0010): prose that holds a currency amount or a percentage is
dropped whole. And every figure in the outgoing answer must be in a tool result of this turn,
or the turn fails closed.
"""
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

_NUMBER = r"\d[\d,]*(?:\.\d+)?"
# A number the customer wrote: "3,000", "3000", "3k", "1.5k", "2m".
# Not preceded by a digit or a point, so "KES3,000" and "Ksh3000" are read as the customer meant.
_SAID_NUMBER = re.compile(rf"(?<![\d.])({_NUMBER})\s*([km])?(?![\w])", re.IGNORECASE)
_CURRENCY = r"(?:KES|KSHS?|SHS?|USD|EUR|GBP|UGX|TZS|RWF|\$|€|£)"
_MONEY = re.compile(
    rf"(?<![A-Za-z]){_CURRENCY}\.?\s*({_NUMBER})\s*([km])?(?![A-Za-z])"
    rf"|({_NUMBER})\s*([km])?\s*(?:/=|/-|{_CURRENCY}(?![A-Za-z])|shillings?\b|bob\b)",
    re.IGNORECASE,
)
_PERCENT = re.compile(rf"({_NUMBER})\s*(?:%|percent\b|per\s+cent\b)", re.IGNORECASE)
_BARE_NUMBER = re.compile(rf"(?<![\w.]){_NUMBER}(?![\w])")


def tokens(text: str) -> list[str]:
    """Lower-case words, as the contract's §11.1 normalises: a hyphen or an apostrophe joins what
    it joined ("M-Pesa" is "mpesa"), a comma between digits is dropped, other punctuation
    separates."""
    text = text.lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"[-'’]", "", text)
    return re.findall(r"[a-z0-9]+", text)


def _value(number: str, suffix: str | None) -> float:
    value = float(number.replace(",", ""))
    return value * {"k": 1_000, "m": 1_000_000}.get((suffix or "").lower(), 1)


def numbers_said(texts: Iterable[str]) -> set[int]:
    """Every whole number the customer wrote, with separators and a k or m suffix normalised.
    Spelled-out numbers are not handled in v1."""
    found: set[int] = set()
    for text in texts:
        for number, suffix in _SAID_NUMBER.findall(text):
            value = _value(number, suffix)
            if value == int(value):
                found.add(int(value))
    return found


@dataclass
class Checked:
    arguments: dict[str, Any]
    dropped: list[str] = field(default_factory=list)       # names from the schema, for the stats
    dropped_unlisted: int = 0                               # names the schema does not have: counted only


def words_said(arguments: dict[str, Any], schema: dict[str, Any], said: list[str],
               stop_words: frozenset[str]) -> Checked:
    """Drops every argument the schema does not list or the customer did not say."""
    properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
    said_tokens = {token for text in said for token in tokens(text)}
    said_numbers = numbers_said(said)
    checked = Checked(arguments={})
    for name, value in arguments.items():
        if name not in properties:
            checked.dropped_unlisted += 1
            continue
        kind = properties[name].get("type") if isinstance(properties[name], dict) else None
        if _was_said(value, kind, said_tokens, said_numbers, stop_words):
            checked.arguments[name] = value
        else:
            checked.dropped.append(name)
    return checked


def _was_said(value: Any, kind: str | None, said_tokens: set[str], said_numbers: set[int],
              stop_words: frozenset[str]) -> bool:
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool) and value in said_numbers
    if kind != "string" or not isinstance(value, str):
        return False
    naming = [token for token in tokens(value) if token not in stop_words]
    if not naming:
        return False
    for token in naming:
        if token in said_tokens:
            continue
        if token.isdigit() and int(token) in said_numbers:
            continue
        return False
    return True


# --- the reply side ----------------------------------------------------------------------------


def figures_in(text: str) -> list[tuple[str, Any]]:
    """Every currency amount and percentage in a text: ("money", minor units) or ("percent", n)."""
    found: list[tuple[str, Any]] = []
    for prefixed, prefix_suffix, suffixed, suffix_suffix in _MONEY.findall(text):
        number, suffix = (prefixed, prefix_suffix) if prefixed else (suffixed, suffix_suffix)
        found.append(("money", round(_value(number, suffix) * 100)))
    for number in _PERCENT.findall(text):
        found.append(("percent", float(number.replace(",", ""))))
    return found


@dataclass(frozen=True)
class ProseScan:
    has_figure: bool
    price_words: list[str]
    bare_numbers: int


def scan_prose(text: str, price_words: Iterable[str]) -> ProseScan:
    """ADR 0010's scan: currency amounts and percentages. A price word ("free", "waived") and a
    bare number are not dropped; they are counted, so that a run can report each one (§10.5)."""
    lowered = text.lower()
    words = [word for word in price_words if re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", lowered)]
    without_money = _PERCENT.sub(" ", _MONEY.sub(" ", text))
    return ProseScan(has_figure=bool(figures_in(text)), price_words=words,
                     bare_numbers=len(_BARE_NUMBER.findall(without_money)))


def _strings(node: Any, skip: frozenset[str] = frozenset({"said", "matched"})) -> Iterable[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            if key not in skip:
                yield from _strings(value, skip)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value, skip)


def _typed(node: Any) -> Iterable[tuple[str, Any]]:
    if isinstance(node, dict):
        if node.get("kind") == "money" and isinstance(node.get("minor"), int):
            yield ("money", node["minor"])
        elif node.get("kind") == "percent" and node.get("value") is not None:
            try:
                yield ("percent", float(str(node["value"])))
            except ValueError:
                pass
        for value in node.values():
            yield from _typed(value)
    elif isinstance(node, list):
        for value in node:
            yield from _typed(value)


def receipts(text: str, results: list[dict[str, Any]]) -> list[tuple[str, Any]]:
    """The figures in an outgoing answer that are in no tool result of this turn. Empty means the
    answer may leave.

    A figure is in a result if it is a typed entry of a row's `figures`, or if it is written in
    the owner's own words there: a band's label, a fee, a condition, a reason. The customer's own
    words (`said`) are not a receipt.
    """
    allowed = set()
    for result in results:
        allowed.update(_typed(result))
        for string in _strings(result):
            allowed.update(figures_in(string))
    return [figure for figure in figures_in(text) if figure not in allowed]
