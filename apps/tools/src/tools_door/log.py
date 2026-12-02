"""The only place a log line is formatted (FR-R-14, contract §8).

A line may carry: a correlation id, the name of one of the door's own tools, a typed outcome or an error code, row ids,
counts and milliseconds. It never carries the question, a tool argument, a `said` value or a
token. That is enforced by shape: `tool_call` takes only those fields, and none is free text
from a caller.
"""
import logging
import re

from tools_door.tools import NAMES as _TOOL_NAMES

log = logging.getLogger("tools_door")

# The facts API takes the customer's words in its query string, and these libraries log each
# request's URL at INFO. That line would be the question, so they are kept to warnings.
_URL_LOGGERS = ("httpx2", "httpcore2", "httpx", "httpcore")
# The SDK's client logs every message it sends at DEBUG, arguments included (measured: its
# logger mcp.client.streamable_http). The door does not use that client, but one process-wide
# DEBUG setting must not be enough to put a question in a log, so the SDK is kept at INFO.
_SDK_LOGGER = "mcp"
# The SDK's Host and Origin check logs the refused header's value at WARNING, and the value is
# whatever the caller sent (measured: "Invalid Origin header: <value>"). A header's value is not
# in the contract's §8, so that logger is held at ERROR. The refusal itself is unchanged: 403 for
# an Origin, 421 for a Host. No line is written for one; the caller has the status.
_HEADER_VALUE_LOGGER = "mcp.server.transport_security"

# experience-service mints the id: [A-Za-z0-9-], at most 64 characters. Anything else is
# logged as "-" so a hostile header cannot forge or split a log line.
_CORRELATION_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_CODE = re.compile(r"^[a-z_]{1,40}$")
# A row id is the facts table's own key, such as ke-tariff-3.2/send-within-kenya/wallet/1-1000.
_ROW_ID = re.compile(r"^[A-Za-z0-9._/-]{1,120}$")


def configure() -> None:
    """Called once at startup, and by the tests."""
    for name in _URL_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    logging.getLogger(_SDK_LOGGER).setLevel(logging.INFO)
    logging.getLogger(_HEADER_VALUE_LOGGER).setLevel(logging.ERROR)
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)


def correlation_id(raw: str | None) -> str:
    return raw if raw and _CORRELATION_ID.match(raw) else "-"


def _code(value: object) -> str:
    return value if isinstance(value, str) and _CODE.match(value) else "-"


def tool_name(value: object) -> str:
    """A tool's name is written only when it is one of the door's own (contract §11.19). A name
    a model made up is text out of a conversation, however harmless its characters."""
    return value if isinstance(value, str) and value in _TOOL_NAMES else "-"


def row_ids(answer: object) -> list[str]:
    """The ids of the rows in a facts answer. Anything that is not shaped like an id is dropped."""
    rows = answer.get("rows") if isinstance(answer, dict) else None
    ids = [row.get("id") for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
    return [i for i in ids if isinstance(i, str) and _ROW_ID.match(i)]


def tool_call(*, correlation: str, tool: str, outcome: str | None, error: str | None,
              rows: list[str], ms: int) -> None:
    log.info(
        "tool call correlation_id=%s tool=%s outcome=%s error=%s rows=%d row_ids=%s ms=%d",
        correlation_id(correlation), tool_name(tool), _code(outcome), _code(error), len(rows),
        ",".join(rows) or "-", ms,
    )


def refused(*, correlation: str, tool: str, reason: str) -> None:
    log.info("tool refused correlation_id=%s tool=%s reason=%s",
             correlation_id(correlation), tool_name(tool), _code(reason))
