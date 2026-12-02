"""Spec scenarios 1 to 6 (R-023), through a real MCP client and the door's real ASGI app.

Written before the server. The facts API and auth-service are fakes in the same process.
"""
import json

import pytest
from mcp.shared.exceptions import MCPError

from tests.conftest import ANSWERS, AUDIENCE, DOOR_SECRET, fixture, running

pytestmark = pytest.mark.anyio

CONTEXT = "com.kalu.mula/context"
MODERN = {"accept": "application/json, text/event-stream", "content-type": "application/json",
          "mcp-protocol-version": "2026-07-28"}


def _arguments(key) -> dict:
    """The tool arguments that make the door send this query to the facts API."""
    query = dict(key)
    out = {name: query[name] for name in ("service", "account_type", "provider", "country") if name in query}
    if "amount" in query:
        out["amount_kes"] = int(query["amount"])
    return out


def _envelope(method: str, params: dict | None = None) -> dict:
    meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {}}
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**(params or {}), "_meta": meta}}


# --- scenario 1: the typed outcome, exactly as the facts API gives it ----------------------


@pytest.mark.parametrize("key,name", list(ANSWERS.items()), ids=list(ANSWERS.values()))
async def test_1_a_call_returns_exactly_what_the_facts_api_gives(keys, key, name):
    async with running(keys) as door, door.client(keys.mint()) as client:
        result = await client.call_tool("lookup_fee", _arguments(key))

    assert result.is_error is False
    assert result.structured_content == fixture(name)
    assert json.loads(result.content[0].text) == fixture(name)
    assert len(result.content) == 1


async def test_1_the_host_lists_the_tools_and_sees_lookup_fee(keys):
    async with running(keys) as door, door.client(keys.mint()) as client:
        listing = await client.list_tools()

    assert [tool.name for tool in listing.tools] == ["lookup_fee"]
    tool = listing.tools[0]
    assert tool.input_schema["required"] == ["service"]
    assert set(tool.input_schema["properties"]) == {"service", "amount_kes", "account_type", "provider", "country"}
    assert tool.output_schema is not None and "outcome" in tool.output_schema["properties"]
    assert listing.cache_scope == "private"


async def test_1_the_door_maps_arguments_one_to_one_and_sets_the_audience_itself(keys):
    async with running(keys) as door, door.client(keys.mint()) as client:
        await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 3000})
        sent = door.upstream.facts_calls[-1]["query"]

    assert sent == {"service": "send to M-Pesa", "amount": "3000", "audience": "customer"}


async def test_1_the_door_calls_the_facts_api_with_its_own_token_never_the_callers(keys):
    caller = keys.mint()
    async with running(keys) as door, door.client(caller) as client:
        await client.call_tool("lookup_fee", {"service": "pesalnk"})
        await client.call_tool("lookup_fee", {"service": "send money"})
        upstream = door.upstream

    sent = [call["authorization"] for call in upstream.facts_calls]
    assert sent == [f"Bearer {upstream.door_token}"] * 2
    assert caller not in "".join(sent)
    # One token, asked for once, with the secret in the body and the scope named.
    assert len(upstream.token_requests) == 1
    request = upstream.token_requests[0]
    assert request["authorization"] is None
    assert request["form"] == {"grant_type": "client_credentials", "client_id": "tool-door",
                               "client_secret": DOOR_SECRET, "scope": "facts.read"}


# --- scenario 2: tiers ----------------------------------------------------------------------


async def test_2_the_partner_sees_the_tier_0_tools(keys):
    partner = keys.mint(client="partner-assistant-test", scopes=("tools.public",))
    async with running(keys) as door, door.client(partner) as client:
        listing = await client.list_tools()
        result = await client.call_tool("lookup_fee", {"service": "pesalnk"})
        sent = door.upstream.facts_calls[-1]["query"]

    assert [tool.name for tool in listing.tools] == ["lookup_fee"]
    assert result.structured_content == fixture("clarify")
    assert sent["audience"] == "customer"


async def test_2_a_partner_claiming_a_staff_audience_is_refused(keys):
    partner = keys.mint(client="partner-assistant-test", scopes=("tools.public",))
    async with running(keys) as door, door.client(partner) as client:
        with pytest.raises(MCPError) as refused:
            await client.call_tool("lookup_fee", {"service": "pesalnk"},
                                   meta={CONTEXT: {"audience": "staff", "channel": "care", "country": "KE"}})
        calls = door.upstream.facts_calls

    assert "tools.staff" in str(refused.value)
    assert calls == [], "the facts API is not reached"


async def test_2_the_host_may_ask_at_staff_audience_and_the_door_passes_it_on(keys):
    async with running(keys) as door, door.client(keys.mint()) as client:
        await client.call_tool("lookup_fee", {"service": "pesalnk"},
                               meta={CONTEXT: {"audience": "staff", "channel": "care", "country": "KE"}})
        sent = door.upstream.facts_calls[-1]["query"]

    assert sent["audience"] == "staff"


async def test_2_a_caller_with_no_tool_scope_lists_nothing_and_a_call_is_refused_too(keys):
    nobody = keys.mint(client="someone", scopes=("facts.read",))
    async with running(keys) as door, door.client(nobody) as client:
        listing = await client.list_tools()
        with pytest.raises(MCPError):
            await client.call_tool("lookup_fee", {"service": "pesalnk"})
        calls = door.upstream.facts_calls

    assert listing.tools == []
    assert calls == []


# --- scenario 3: 401 ------------------------------------------------------------------------


@pytest.mark.parametrize("which", ["none", "expired", "other_audience", "other_issuer", "wrong_signature",
                                   "unknown_key", "not_a_token", "audience_list_without_the_door"])
async def test_3_no_token_an_expired_token_or_one_for_another_audience_is_401(keys, which):
    token = {
        "none": None,
        "expired": keys.mint(lifetime=-60),
        "other_audience": keys.mint(client="tool-door", scopes=("facts.read",), audience="facts-service"),
        "other_issuer": keys.mint(issuer="http://someone-else.test"),
        "wrong_signature": keys.mint(wrong_key=True),
        "unknown_key": keys.mint(kid="another-key"),
        "not_a_token": "not-a-token",
        "audience_list_without_the_door": keys.mint(audience=["finmate", "account"]),
    }[which]
    async with running(keys) as door, door.http(token) as http:
        response = await http.post("/mcp", json=_envelope("tools/list"), headers={**MODERN, "mcp-method": "tools/list"})
        calls = door.upstream.facts_calls

    assert response.status_code == 401
    assert response.headers["www-authenticate"].startswith("Bearer")
    assert calls == []


async def test_3_a_good_token_is_accepted_with_scope_as_an_array_or_a_string(keys):
    for as_string in (False, True):
        async with running(keys) as door, door.client(keys.mint(scope_as_string=as_string)) as client:
            assert [tool.name for tool in (await client.list_tools()).tools] == ["lookup_fee"]


async def test_3_an_audience_list_that_names_the_door_is_accepted(keys):
    async with running(keys) as door, door.client(keys.mint(audience=["finmate", AUDIENCE])) as client:
        assert len((await client.list_tools()).tools) == 1


# --- scenario 4: one revision ----------------------------------------------------------------


async def test_4_the_older_initialize_handshake_is_refused_and_the_error_names_the_revision(keys):
    initialize = {"jsonrpc": "2.0", "id": 7, "method": "initialize",
                  "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                             "clientInfo": {"name": "old", "version": "1"}}}
    async with running(keys) as door, door.http(keys.mint()) as http:
        no_header = await http.post("/mcp", json=initialize, headers={"accept": MODERN["accept"]})
        old_header = await http.post("/mcp", json=initialize,
                                     headers={"accept": MODERN["accept"], "mcp-protocol-version": "2025-11-25"})
        old_get = await http.get("/mcp", headers={"accept": "text/event-stream"})

    for response in (no_header, old_header):
        assert response.status_code == 400
        body = response.json()
        assert body["id"] == 7
        assert body["error"]["code"] == -32022
        assert body["error"]["data"]["supported"] == ["2026-07-28"]
        assert "2026-07-28" in body["error"]["message"]
        assert "mcp-session-id" not in response.headers
    assert no_header.json()["error"]["data"]["requested"] == "2025-11-25"
    assert old_get.status_code == 400 and old_get.json()["error"]["data"]["supported"] == ["2026-07-28"]


async def test_4_the_sdk_client_in_legacy_mode_cannot_connect(keys):
    async with running(keys) as door:
        with pytest.raises(Exception) as failed:
            async with door.client(keys.mint(), mode="legacy") as client:
                await client.list_tools()
    assert "2026-07-28" in repr(failed.value) or "Unsupported protocol version" in repr(failed.value)


async def test_4_server_discover_answers_with_the_one_revision(keys):
    async with running(keys) as door, door.http(keys.mint()) as http:
        response = await http.post("/mcp", json=_envelope("server/discover"),
                                   headers={**MODERN, "mcp-method": "server/discover"})

    assert response.status_code == 200
    assert response.json()["result"]["supportedVersions"] == ["2026-07-28"]


async def test_4_an_origin_that_is_not_allowed_is_refused(keys):
    async with running(keys) as door, door.http(keys.mint()) as http:
        response = await http.post("/mcp", json=_envelope("server/discover"),
                                   headers={**MODERN, "mcp-method": "server/discover", "origin": "http://evil.example"})

    assert response.status_code == 403


# --- scenario 5: headers ---------------------------------------------------------------------


async def test_5_a_call_carries_mcp_method_and_mcp_name_and_no_mcp_param(keys):
    async with running(keys) as door, door.client(keys.mint()) as client:
        await client.list_tools()
        await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 3000})
        calls = [h for h in door.seen_headers if h.get("mcp-method") == "tools/call"]

    assert len(calls) == 1
    headers = calls[0]
    assert headers["mcp-method"] == "tools/call"
    assert headers["mcp-name"] == "lookup_fee"
    assert headers["mcp-protocol-version"] == "2026-07-28"
    assert not [name for name in headers if name.startswith("mcp-param")]
    assert "mcp-session-id" not in headers
    # The customer's words are in the body and in no header.
    assert not [value for value in headers.values() if "M-Pesa" in value or "3000" in value]


# --- scenario 6: the facts service is down -----------------------------------------------------


@pytest.mark.parametrize("fault,code", [("down", "facts_unreachable"), ("slow", "facts_timeout"),
                                        (500, "facts_failed"), (503, "facts_failed"),
                                        (400, "facts_rejected"), (403, "facts_unauthorized")])
async def test_6_an_upstream_failure_is_a_tool_execution_error_with_a_code_and_no_figure(keys, fault, code):
    async with running(keys) as door, door.client(keys.mint()) as client:
        if fault in ("down", "slow"):
            setattr(door.facts_transport, fault, True)
        else:
            door.upstream.facts_status = fault
        result = await client.call_tool("lookup_fee", {"service": "send to M-Pesa", "amount_kes": 3000})

    assert result.is_error is True
    assert result.structured_content == {"error": {"code": code}}
    assert json.loads(result.content[0].text) == {"error": {"code": code}}
    text = json.dumps(result.model_dump(mode="json"))
    assert "KES" not in text and "rows" not in text and "15" not in text


@pytest.mark.parametrize("fault,code", [("down", "token_unreachable"), (401, "token_refused")])
async def test_6_no_token_for_the_facts_service_is_an_execution_error_too(keys, fault, code):
    async with running(keys) as door, door.client(keys.mint()) as client:
        await client.list_tools()          # the caller's own token is checked before auth goes down
        if fault == "down":
            door.auth_transport.down = True
        else:
            door.upstream.token_status = fault
        result = await client.call_tool("lookup_fee", {"service": "pesalnk"})
        calls = door.upstream.facts_calls

    assert result.is_error is True
    assert result.structured_content == {"error": {"code": code}}
    assert calls == []


async def test_6_an_answer_that_is_not_a_typed_outcome_is_not_passed_on(keys):
    async with running(keys) as door, door.client(keys.mint()) as client:
        door.upstream.facts_status = 204
        result = await client.call_tool("lookup_fee", {"service": "pesalnk"})

    assert result.is_error is True
    assert result.structured_content == {"error": {"code": "facts_failed"}}
