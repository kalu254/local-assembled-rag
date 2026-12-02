"""`lookup_fee`, backed by `GET /v1/facts/fees` (contract §3.1 and §4.4).

Every string parameter is the customer's own words. No parameter is an enumeration: the schema
gives the model nothing to pick from. No parameter is marked `x-mcp-header`, so the customer's
words stay in the request body (FR-R-11). The context — audience, channel, country of the
deployment — is not here at all; it comes from `_meta`.
"""
from typing import Any

NAME = "lookup_fee"

DESCRIPTION = (
    "Look up what the bank charges for something, from the bank's own tariff. Pass the customer's "
    "own words; do not correct, translate or complete them. Leave a parameter out if the customer "
    "did not say it. The answer is one of: ok (the rows that answer), clarify (the words are near "
    "something listed), needs_input (a value is missing), not_listed (the words match nothing "
    "listed), not_available (listed, but a rule excludes this case)."
)

INPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "service": {
            "type": "string",
            "description": "What the customer wants to do or pay for, in the customer's own words.",
        },
        "amount_kes": {
            "type": "integer",
            "description": "The amount in whole Kenya shillings, only if the customer said one.",
        },
        "account_type": {
            "type": "string",
            "description": "The customer's account type, in the customer's own words, only if said.",
        },
        "provider": {
            "type": "string",
            "description": "The wallet or bank the customer named, in the customer's own words, only if said.",
        },
        "country": {
            "type": "string",
            "description": "A country the customer named, in the customer's own words, only if said.",
        },
    },
    "required": ["service"],
    "additionalProperties": False,
}

# The typed outcome of contract §2. The door declares its shape and returns it unchanged, so the
# schema names the outcomes and leaves the rest to the facts API.
OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "outcome": {"enum": ["ok", "clarify", "needs_input", "not_listed", "not_available"]},
        "matched": {"type": "object"},
    },
    "required": ["outcome"],
}

# Tool argument -> the plain API's parameter. One to one.
_PARAMETERS = {
    "service": "service",
    "amount_kes": "amount",
    "account_type": "account_type",
    "provider": "provider",
    "country": "country",
}


class BadArguments(Exception):
    """An argument the schema does not allow. The message names the argument, never its value."""


def to_query(arguments: dict[str, Any] | None, audience: str) -> dict[str, Any]:
    """The plain API's query for these arguments. Values pass through as they were given."""
    arguments = arguments or {}
    unknown = sorted(set(arguments) - set(_PARAMETERS))
    if unknown:
        raise BadArguments(f"unknown argument: {', '.join(unknown)}")
    service = arguments.get("service")
    if not isinstance(service, str):
        raise BadArguments("service is required and must be a string")
    query: dict[str, Any] = {}
    for name, parameter in _PARAMETERS.items():
        value = arguments.get(name)
        if value is None:
            continue
        if name == "amount_kes":
            if isinstance(value, bool) or not isinstance(value, int):
                raise BadArguments("amount_kes must be an integer")
        elif not isinstance(value, str):
            raise BadArguments(f"{name} must be a string")
        query[parameter] = value
    # Set by the door's code from the context, never by a model (contract §3.1).
    query["audience"] = audience
    return query
