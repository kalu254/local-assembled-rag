"""R-029, FR-R-14: no argument, no `said` value and no token in any log line.

Every logger in the process is captured at DEBUG, the SDK's and the HTTP library's included,
after the door has configured logging as it does at startup. The calls use values that occur
nowhere else, so finding one in a line means an argument was logged.
"""
import logging

import pytest
from mcp.shared.exceptions import MCPError

from tests.conftest import DOOR_SECRET, running
from tools_door import log

pytestmark = pytest.mark.anyio

SECRETS_OF_THE_QUESTION = ["send to M-Pesa", "M-Pesa", "3000", "75000", "pesalnk", "MTN MoMo", "Zanzibar-Q",
                           "Mula Qwerty", "wallet-zz", "send+to", "send%20to"]


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines: list[str] = []

    def emit(self, record):
        self.lines.append(f"{record.name} {record.getMessage()}")


@pytest.fixture
def lines():
    log.configure()
    root = logging.getLogger()
    capture, level = _Capture(), root.level
    root.addHandler(capture)
    root.setLevel(logging.DEBUG)
    door_level = log.log.level
    log.log.setLevel(logging.DEBUG)
    yield capture.lines
    root.removeHandler(capture)
    root.setLevel(level)
    log.log.setLevel(door_level)


async def test_no_argument_reaches_a_log_line(keys, lines):
    caller = keys.mint()
    async with running(keys) as door, door.client(caller, headers={"x-correlation-id": "corr-123"}) as client:
        await client.list_tools()
        await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 3000})
        await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 75000})
        await client.call_tool("lookup_fee", {"service": "pesalnk"})
        await client.call_tool("lookup_fee", {"service": "send to mobile wallet", "provider": "MTN MoMo"})
        # An answer the fake does not know: a 400 from the facts API.
        await client.call_tool("lookup_fee", {"service": "wallet-zz", "account_type": "Mula Qwerty",
                                              "country": "Zanzibar-Q"})
        with pytest.raises(MCPError):
            await client.call_tool("lookup_fee", {"service": "pesalnk", "account": "Mula Qwerty"})
        with pytest.raises(MCPError):
            await client.call_tool("lookup_fee", {"service": 3000})
        door.facts_transport.down = True
        await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 3000})
        door_token = door.upstream.door_token

    text = "\n".join(lines)
    door_lines = [line for line in lines if line.startswith("tools_door ")]
    assert len(door_lines) == 8, door_lines
    for value in SECRETS_OF_THE_QUESTION:
        assert value not in text, f"{value!r} is in a log line"
    for secret in (caller, door_token, DOOR_SECRET):
        assert secret not in text
    # What a line does carry: ids, typed outcomes, codes, counts, milliseconds.
    assert "correlation_id=corr-123 tool=lookup_fee outcome=ok error=- rows=1 " \
           "row_ids=ke-tariff-3.2/send-within-kenya/wallet/1001-5000" in text
    assert "outcome=not_available" in text and "outcome=clarify" in text and "outcome=not_listed" in text
    assert "error=facts_rejected" in text and "error=facts_unreachable" in text
    assert "reason=bad_arguments" in text


async def test_a_refused_audience_is_logged_by_code(keys, lines):
    partner = keys.mint(client="partner-assistant-test", scopes=("tools.public",))
    async with running(keys) as door, door.client(partner) as client:
        with pytest.raises(MCPError):
            await client.call_tool("lookup_fee", {"service": "pesalnk"},
                                   meta={"com.kalu.mula/context": {"audience": "staff"}})

    assert [line for line in lines if line.startswith("tools_door ")] == [
        "tools_door tool refused correlation_id=- tool=lookup_fee reason=staff_needs_scope"]


async def test_a_tool_name_the_door_does_not_have_is_never_written(keys, lines):
    # R-033, contract §11.19: a name a model made up is text out of a conversation.
    async with running(keys) as door, door.client(keys.mint()) as client:
        for made_up in ("send_money_to_mpesa_fee", "lookup_fees", "x"):
            with pytest.raises(MCPError):
                await client.call_tool(made_up, {"service": "pesalnk"})

    door_lines = [line for line in lines if line.startswith("tools_door ")]
    assert door_lines == ["tools_door tool refused correlation_id=- tool=- reason=tool_not_allowed"] * 3
    assert "mpesa" not in "\n".join(lines) and "lookup_fees" not in "\n".join(lines)


@pytest.mark.parametrize("header,value,status", [
    ("origin", "http://please-send-3000-to-my-mum.example", 403),
    ("host", "send-3000-to-my-mum.example", 421),
])
async def test_a_refused_origin_or_host_writes_no_line_holding_its_value(keys, lines, header, value, status):
    # R-034: the SDK logs "Invalid Origin header: <value>" and "Invalid Host header: <value>" at
    # WARNING, and the value is whatever the caller sent. A header's value is not in contract §8.
    body = {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {"_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}}}
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json",
               "mcp-protocol-version": "2026-07-28", "mcp-method": "server/discover", header: value}
    async with running(keys) as door, door.http(keys.mint()) as http:
        response = await http.post("/mcp", json=body, headers=headers)

    assert response.status_code == status, "the refusal itself is unchanged"
    text = "\n".join(lines)
    assert value not in text and "my-mum" not in text


def test_the_sdks_transport_security_logger_is_held_at_error():
    log.configure()
    assert logging.getLogger("mcp.server.transport_security").getEffectiveLevel() >= logging.ERROR


def test_only_the_doors_own_tool_names_are_written():
    assert log.tool_name("lookup_fee") == "lookup_fee"
    for other in ("send_money_to_mpesa_fee", "lookup_fees", "LOOKUP_FEE", "lookup_fee ", "", None, 7):
        assert log.tool_name(other) == "-"


def test_a_log_line_cannot_be_forged_through_a_field():
    # A hostile correlation id, tool name or row id is replaced, never written.
    assert log.correlation_id("abc\nINFO forged") == "-"
    assert log.correlation_id("x" * 65) == "-"
    assert log.correlation_id("corr-1") == "corr-1"
    assert log.row_ids({"rows": [{"id": "ke-tariff-3.2/a/b"}, {"id": "send to M-Pesa"}, {"id": 5}, "x"]}) \
        == ["ke-tariff-3.2/a/b"]
    assert log.row_ids({"rows": "send to M-Pesa"}) == [] and log.row_ids(None) == []


def test_the_http_library_is_kept_from_logging_urls():
    # It logs each request's URL at INFO, and the facts API takes the question in its query.
    log.configure()
    for name in ("httpx2", "httpcore2"):
        assert logging.getLogger(name).getEffectiveLevel() >= logging.WARNING


def test_the_sdk_is_kept_from_logging_messages():
    # Its client logs each message it sends at DEBUG, arguments included.
    log.configure()
    assert logging.getLogger("mcp.client.streamable_http").getEffectiveLevel() >= logging.INFO
    assert logging.getLogger("mcp.server.lowlevel.server").getEffectiveLevel() >= logging.INFO
