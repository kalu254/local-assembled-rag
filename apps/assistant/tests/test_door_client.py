"""R-043, FR-R-17: the host's door client, against the real door.

The door of `apps/tools` runs in this process, with its own fake auth-service and facts-service
(its test harness, loaded from its folder). Nothing here is mocked between the host's client and
the door: the SDK's client speaks MCP to the door's ASGI app. No socket is opened.
"""
import importlib.util
import sys
from pathlib import Path

import httpx2
import pytest

from assistant.door import DoorError, HostToken, McpDoor

pytestmark = pytest.mark.anyio

TOOLS = Path(__file__).resolve().parents[2] / "tools"
CONTEXT = {"audience": "customer", "channel": "app", "country": "KE"}


def _door_harness():
    """The door's own conftest, under another name: this folder has a `tests` package too."""
    sys.path.insert(0, str(TOOLS / "src"))
    spec = importlib.util.spec_from_file_location("door_harness", TOOLS / "tests" / "conftest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


H = _door_harness()


@pytest.fixture(scope="module")
def keys():
    from cryptography.hazmat.primitives.asymmetric import rsa
    make = lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048)  # noqa: E731
    return H.Keys(private=make(), other=make())


class Auth:
    """A token endpoint for the host: the secret in the body, the scope asked for, no Basic."""

    def __init__(self, keys, scopes_granted=("tools.public",), status=200, lifetime=299):
        self.keys, self.granted, self.status, self.lifetime = keys, scopes_granted, status, lifetime
        self.requests: list[dict] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        form = dict(pair.split("=", 1) for pair in request.content.decode().split("&"))
        self.requests.append({"form": form, "authorization": request.headers.get("authorization")})
        if self.status != 200 or request.headers.get("authorization"):
            return httpx2.Response(401, json={"error": "invalid_client"})
        token = self.keys.mint(client="assistant-host", scopes=self.granted, audience=H.AUDIENCE)
        return httpx2.Response(200, json={"access_token": token, "token_type": "Bearer", "expires_in": self.lifetime})


def host_door(harness, auth, seen=None):
    token = HostToken(token_url="http://auth.test/v1/token", client_id="assistant-host",
                      client_secret="host-secret-for-tests", scope="tools.public",
                      http=httpx2.AsyncClient(transport=httpx2.MockTransport(auth.handler)))

    def factory(headers):
        async def record(request):
            if seen is not None:
                seen.append({k.lower(): v for k, v in request.headers.items()})
        return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=harness.app), headers=headers,
                                  event_hooks={"request": [record]})

    return McpDoor(url=f"{H.DOOR_URL}/mcp", token=token, http_factory=factory), token


async def test_the_host_lists_the_doors_tools_with_its_own_token(keys):
    auth = Auth(keys)
    async with H.running(keys) as harness:
        door, _ = host_door(harness, auth)
        tools = await door.tools(correlation="corr-1")

    assert [tool.name for tool in tools] == ["lookup_fee"]
    assert tools[0].input_schema["required"] == ["service"]
    # The secret in the body, the scope asked for, and no HTTP Basic (contract §11.11).
    assert auth.requests == [{"authorization": None, "form": {
        "grant_type": "client_credentials", "client_id": "assistant-host",
        "client_secret": "host-secret-for-tests", "scope": "tools.public"}}]


@pytest.mark.parametrize("arguments,name", [
    ({"service": "send to M-Pesa", "amount_kes": 3000}, "ok"),
    ({"service": "pesalnk"}, "clarify"),
    ({"service": "send to mobile wallet", "provider": "MTN MoMo"}, "not_listed"),
    ({"service": "send to M-Pesa", "amount_kes": 75000}, "not_available"),
    ({"service": "send money"}, "needs_input"),
])
async def test_a_call_returns_the_typed_outcome_the_door_gave(keys, arguments, name):
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys))
        answer = await door.call("lookup_fee", arguments, context=CONTEXT, correlation="corr-1")

    assert answer == H.fixture(name)


async def test_the_context_travels_in_meta_and_never_in_an_argument_or_a_header(keys):
    seen: list[dict] = []
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys, scopes_granted=("tools.public", "tools.staff")), seen)
        await door.call("lookup_fee", {"service": "pesalnk"}, context={**CONTEXT, "audience": "staff"},
                        correlation="corr-9")
        sent = harness.upstream.facts_calls[-1]

    # The door read `staff` from _meta and passed it on; the arguments held only the service.
    assert sent["query"] == {"service": "pesalnk", "audience": "staff"}
    assert sent["correlation"] == "corr-9"
    call = [h for h in seen if h.get("mcp-method") == "tools/call"][0]
    assert call["mcp-protocol-version"] == "2026-07-28" and call["mcp-name"] == "lookup_fee"
    assert call["x-correlation-id"] == "corr-9" and call["authorization"].startswith("Bearer ")
    assert not [k for k in call if k.startswith("mcp-param")]
    assert not [v for v in call.values() if "pesalnk" in v or "staff" in v]


async def test_one_token_serves_many_calls_and_a_new_one_is_asked_for_when_it_is_old(keys):
    auth = Auth(keys, lifetime=20)       # shorter than the margin, so it is never reused
    fresh = Auth(keys)
    async with H.running(keys) as harness:
        short, _ = host_door(harness, auth)
        long, _ = host_door(harness, fresh)
        for door in (short, long):
            await door.tools(correlation="-")
            await door.call("lookup_fee", {"service": "pesalnk"}, context=CONTEXT, correlation="-")

    assert len(auth.requests) == 2 and len(fresh.requests) == 1


@pytest.mark.parametrize("fault,code", [("down", "facts_unreachable"), ("slow", "facts_timeout")])
async def test_a_tool_execution_error_carries_the_doors_code(keys, fault, code):
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys))
        setattr(harness.facts_transport, fault, True)
        with pytest.raises(DoorError) as failed:
            await door.call("lookup_fee", {"service": "pesalnk"}, context=CONTEXT, correlation="-")

    assert failed.value.code == code


async def test_a_token_the_auth_service_refuses_is_a_code_and_the_door_is_not_reached(keys):
    seen: list[dict] = []
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys, status=401), seen)
        with pytest.raises(DoorError) as failed:
            await door.tools(correlation="-")

    assert failed.value.code == "token_refused" and seen == []


async def test_a_door_that_refuses_the_hosts_token_is_a_code_and_the_token_is_forgotten(keys):
    class WrongAudience(Auth):
        def handler(self, request):
            self.requests.append({})
            token = self.keys.mint(client="assistant-host", scopes=("tools.public",), audience="facts-service")
            return httpx2.Response(200, json={"access_token": token, "expires_in": 299})

    auth = WrongAudience(keys)
    async with H.running(keys) as harness:
        door, token = host_door(harness, auth)
        for _ in range(2):
            with pytest.raises(DoorError) as failed:
                await door.tools(correlation="-")
            assert failed.value.code == "door_unauthorized"

    assert len(auth.requests) == 2, "the refused token was not kept"


async def test_a_door_that_cannot_be_reached_is_a_code(keys):
    def refuse(request):
        raise httpx2.ConnectError("connection refused", request=request)

    token = HostToken(token_url="http://auth.test/v1/token", client_id="assistant-host", client_secret="x",
                      scope="tools.public", http=httpx2.AsyncClient(transport=httpx2.MockTransport(Auth(keys).handler)))
    door = McpDoor(url="http://door.test/mcp", token=token,
                   http_factory=lambda headers: httpx2.AsyncClient(transport=httpx2.MockTransport(refuse), headers=headers))
    for operation in (door.tools(correlation="-"),
                      door.call("lookup_fee", {"service": "x"}, context=CONTEXT, correlation="-")):
        with pytest.raises(DoorError) as failed:
            await operation
        assert failed.value.code == "door_unreachable"


async def test_a_call_the_door_refuses_is_a_code_and_not_a_crash(keys):
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys))
        with pytest.raises(DoorError) as failed:
            await door.call("lookup_fee", {"service": "pesalnk"}, context={**CONTEXT, "audience": "staff"},
                            correlation="-")

    assert failed.value.code == "door_refused"


async def test_a_whole_turn_through_the_real_door(keys):
    """The loop, the hooks and the blocks on the host's side; MCP, the door and its fakes on the
    other. Only the model is scripted."""
    from assistant.loop import run_turn
    from assistant.skill import load_profile
    from tests.conftest import ScriptedModel, call, reply, settings

    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=3000, account_type="Mula Plus"))])
    async with H.running(keys) as harness:
        door, _ = host_door(harness, Auth(keys))
        events = [event async for event in run_turn(
            [{"role": "user", "content": "How much is the fee to send KES 3,000 to M-Pesa?"}],
            profile=load_profile("customer-app"), country=None, model=model, door=door, settings=settings(),
            correlation="corr-1")]
        sent = harness.upstream.facts_calls[-1]["query"]

    assert sent == {"service": "send to M-Pesa", "amount": "3000", "audience": "customer"}
    assert [event["type"] for event in events] == ["block", "completed"]
    assert events[0]["block"]["text"] == "To M-Pesa or other mobile wallet, KES 1,001 to 5,000: KES 15."
    assert events[1]["outcome"] == "answered" and events[1]["stats"]["args_dropped"] == ["account_type"]
