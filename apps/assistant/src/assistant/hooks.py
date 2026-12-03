"""The hooks: what the model asked for, and what it wrote, checked by code.

Before a lookup (FR-R-19): an argument stays only if it is in the tool's listed schema and the
customer said it. Every naming word of a string must be in the customer's own messages of this
conversation; a number must equal one the customer wrote. What fails is dropped, and the call
goes ahead without it.

Before the reply (FR-R-21, contract §11.26): no sentence of the model's is sent in the first
version. What it wrote is scanned for a currency amount, a percentage, a price word and a bare
number, for the counts in a turn's stats. And every figure in the outgoing answer must be in a
tool result of this turn, or the turn fails closed.
"""
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

_NUMBER = r"\d[\d,]*(?:\.\d+)?"
# A number the customer wrote: "3,000", "3000", "3k", "1.5k", "2m".
# Not preceded by a digit or a point, so "KES3,000" and "Ksh3000" are read as the customer meant.
# A k or m is a suffix only when nothing joins on to it: "3000 m-pesa" is 3000 and a name.
_SAID_NUMBER = re.compile(rf"(?<![\d.])({_NUMBER})(?:\s*([km])(?![\w-]))?(?![\w])", re.IGNORECASE)
_CURRENCY = r"(?:KES|KSHS?|SHS?|USD|EUR|GBP|UGX|TZS|RWF|\$|€|£)"
_MONEY = re.compile(
    rf"(?<![A-Za-z]){_CURRENCY}\.?\s*({_NUMBER})(?:\s*([km])(?![\w-]))?(?![A-Za-z])"
    rf"|({_NUMBER})\s*([km])?\s*(?:/=|/-|{_CURRENCY}(?![A-Za-z])|shillings?\b|bob\b)",
    re.IGNORECASE,
)
CURRENCY_WORD = re.compile(rf"(?<![A-Za-z])(?:{_CURRENCY}|shillings?|bob)(?![A-Za-z])|/=", re.IGNORECASE)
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


# The repairs the host's code may make to what the model passes (FR-R-19; the user, 2 December
# 2026). Each is counted in a turn's stats under one of these names, and under no other.
# The host drops a lookup, or a part of one, for nothing that is not in FR-R-19's list (the user,
# 3 December 2026).
REPAIRS = ("number_out_of_name", "amount_from_name", "word_form", "duplicate_lookup")

# A suffix, and the shortest stem it may leave. The longer endings need a longer stem, so that
# "withdrawal" is "withdraw" while "personal" is not "person" and "statement" is not "state".
_SUFFIXES = (("ments", 6), ("ment", 6), ("ings", 4), ("ing", 4), ("als", 7), ("al", 7), ("ed", 4), ("es", 4),
             ("s", 3))
# "-ly" makes another form only of a word of time (FR-R-19; the user, 3 December 2026). Off any
# other word it makes a different word, and often one the tariff names: "personally" is not
# "personal", "swiftly" is not "SWIFT". So it comes off these words and no other, each written
# out with what is left: "daily" is "day", which no rule of letters gives. "timely" is not here:
# it is not a form of "time".
_OF_TIME = {"hourly": "hour", "daily": "day", "weekly": "week", "fortnightly": "fortnight", "monthly": "month",
            "quarterly": "quarter", "yearly": "year", "annually": "annual"}
# The endings in front of which a short verb doubles its last letter: "get", "getting".
_DOUBLING = ("ings", "ing", "ed")
# Letters a four-letter word ends in doubled without any ending: "bill", "pass", "staff", "buzz".
_DOUBLED_ANYWAY = "lsfz"


def stem(word: str) -> str:
    """A crude stem, so that another form of a word the customer wrote counts as that word:
    "refund" and "refunded", "withdraw" and "withdrawal", "charge" and "charges", "month" and
    "monthly", "get" and "getting", "pay" and "paying", "run" and "running". It never makes two
    different words the same on meaning: "replacement" is not "new", and "personally" is not
    "personal"."""
    if word in _OF_TIME:
        return _OF_TIME[word]
    for suffix, shortest in _SUFFIXES:
        if not word.endswith(suffix):
            continue
        left = word[: -len(suffix)]
        # "paying" is "pay": three letters are enough before "ing" when the last is a y, which
        # never doubles and is never dropped. "outing" is not "out", and "string" not "str".
        short_y = suffix in ("ing", "ings") and len(left) == 3 and left.endswith("y")
        if len(left) >= shortest or short_y:
            word = left
            if (suffix in _DOUBLING and len(word) == 4 and word[-1] == word[-2]
                    and word[-1] not in "aeiou" + _DOUBLED_ANYWAY):
                word = word[:-1]              # "gett(ing)" -> "get", "runn(ing)" -> "run"
            break
    if len(word) >= 5 and word[-1] == word[-2] and word[-1] not in "aeiou":
        word = word[:-1]                      # "transferr(ing)" -> "transfer"
    return word[:-1] if len(word) >= 5 and word.endswith("e") else word


@dataclass
class Said:
    """The customer's own words, from their messages of this conversation and nothing else."""

    words: set[str]
    stems: set[str]
    joined: set[str]          # two or three words in a row, written as one: "m pesa" -> "mpesa"
    numbers: set[int]
    money: set[int]           # whole amounts the customer wrote as money, with a currency word or sign

    @classmethod
    def of(cls, texts: list[str]) -> "Said":
        words: set[str] = set()
        joined: set[str] = set()
        money: set[int] = set()
        for text in texts:
            row = tokens(text)
            words.update(row)
            for size in (2, 3):
                joined.update("".join(row[i:i + size]) for i in range(len(row) - size + 1))
            money.update(minor // 100 for kind, minor in figures_in(text) if kind == "money" and minor % 100 == 0)
        return cls(words=words, stems={stem(w) for w in words}, joined=joined, numbers=numbers_said(texts),
                   money=money)


@dataclass
class Checked:
    arguments: dict[str, Any]
    dropped: list[str] = field(default_factory=list)       # names from the schema, for the stats
    dropped_unlisted: int = 0                               # names the schema does not have: counted only
    repairs: dict[str, int] = field(default_factory=dict)

    def repaired(self, name: str) -> None:
        assert name in REPAIRS
        self.repairs[name] = self.repairs.get(name, 0) + 1


def _number_out_of(name: str) -> tuple[str, list[int]]:
    """A name with every number taken out, and any currency word beside one; and the whole
    numbers that were in it. A number in a name names nothing (contract §11.20)."""
    found: list[int] = []

    def take(match: re.Match[str]) -> str:
        groups = [g for g in match.groups() if g]
        number = next(g for g in groups if g[0].isdigit())
        suffix = next((g for g in groups if g.lower() in ("k", "m")), None)
        value = _value(number, suffix)
        if value == int(value):
            found.append(int(value))
        return " "

    without = _SAID_NUMBER.sub(take, _MONEY.sub(take, name))
    return re.sub(r"\s+", " ", without).strip(" ,.;:"), found


def words_said(arguments: dict[str, Any], schema: dict[str, Any], said: list[str],
               stop_words: frozenset[str]) -> Checked:
    """Repairs what may be repaired, then drops every argument the schema does not list or the
    customer did not say."""
    properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
    heard = Said.of(said)
    checked = Checked(arguments={})
    arguments = dict(arguments)

    # A number inside a name comes out of it. It becomes the amount only when the call carries
    # none and the customer wrote that number as money.
    amount_name = next((n for n, p in properties.items() if isinstance(p, dict) and p.get("type") == "integer"), None)
    for name, value in list(arguments.items()):
        kind = properties.get(name, {}).get("type") if isinstance(properties.get(name), dict) else None
        if kind != "string" or not isinstance(value, str) or not re.search(r"\d", value):
            continue
        cleaned, numbers = _number_out_of(value)
        if not numbers:
            continue
        arguments[name] = cleaned
        checked.repaired("number_out_of_name")
        if amount_name and arguments.get(amount_name) is None:
            written = next((n for n in numbers if n in heard.money), None)
            if written is not None:
                arguments[amount_name] = written
                checked.repaired("amount_from_name")

    for name, value in arguments.items():
        if name not in properties:
            checked.dropped_unlisted += 1
            continue
        kind = properties[name].get("type") if isinstance(properties[name], dict) else None
        verdict = _was_said(value, kind, heard, stop_words)
        if verdict is None:
            checked.dropped.append(name)
            continue
        checked.arguments[name] = value
        if verdict:
            checked.repaired("word_form")
    return checked


def _was_said(value: Any, kind: str | None, heard: Said, stop_words: frozenset[str]) -> bool | None:
    """None: not said, drop it. False: said as written. True: said in another form of the
    customer's words, which is allowed in a name and never in an amount."""
    if kind == "integer":
        said = isinstance(value, int) and not isinstance(value, bool) and value in heard.numbers
        return False if said else None
    if kind != "string" or not isinstance(value, str):
        return None
    naming = [token for token in tokens(value) if token not in stop_words]
    if not naming:
        return None
    other_form = False
    index = 0
    while index < len(naming):
        token = naming[index]
        if token in heard.words:
            index += 1
            continue
        # The same letters, spaced, joined or hyphenated another way.
        if token in heard.joined:
            other_form, index = True, index + 1
            continue
        pair = "".join(naming[index:index + 2])
        triple = "".join(naming[index:index + 3])
        if len(naming) - index >= 3 and triple in heard.words:
            other_form, index = True, index + 3
            continue
        if len(naming) - index >= 2 and pair in heard.words:
            other_form, index = True, index + 2
            continue
        # Another form of the same word.
        if not token.isdigit() and stem(token) in heard.stems:
            other_form, index = True, index + 1
            continue
        return None
    return other_form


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
    """ADR 0010's scan: currency amounts and percentages, and beside them the price words
    ("free", "waived") and the bare numbers, so that a run can report each one (§10.5). In the
    first version nothing the model writes is sent, whatever this finds (§11.26)."""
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
