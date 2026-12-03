"""A scripted model and a fake door (spec scenario 15): no test here needs Ollama, the door,
the backend or a socket."""
import json
import socket
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

FIXTURES = Path(__file__).parent / "fixtures"
API_TOKEN = "host-token-for-tests"


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


@pytest.fixture(autouse=True)
def no_sockets(monkeypatch):
    """Scenario 15, enforced: a test that tries to connect anywhere fails."""

    def refuse(self, *args, **kwargs):
        raise AssertionError("a unit test tried to open a network connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)


@pytest.fixture
def anyio_backend():
    return "asyncio"


LOOKUP_FEE = {
    "name": "lookup_fee",
    "description": "Look up what the bank charges for something.",
    "input_schema": {
        "type": "object",
        "properties": {"service": {"type": "string"}, "amount_kes": {"type": "integer"},
                       "account_type": {"type": "string"}, "provider": {"type": "string"},
                       "country": {"type": "string"}},
        "required": ["service"], "additionalProperties": False,
    },
}


def call(name="lookup_fee", **arguments):
    from assistant.model import ToolCall
    return ToolCall(name=name, arguments=arguments)


def reply(text="", *calls, prompt_tokens=100, completion_tokens=10):
    from assistant.model import Reply
    return Reply(text=text, tool_calls=list(calls), prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)


@dataclass
class ScriptedModel:
    """Says what it is told to, in order, and records what it was shown. The last reply repeats."""

    replies: list
    seen: list = field(default_factory=list)
    delay: float = 0.0

    async def chat(self, messages, tools):
        import anyio
        self.seen.append({"messages": [dict(m) for m in messages], "tools": tools})
        if self.delay:
            await anyio.sleep(self.delay)
        index = min(len(self.seen), len(self.replies)) - 1
        return self.replies[index]


@dataclass
class FakeDoor:
    """Answers `lookup_fee` from fixtures, by the arguments it is sent, and records them."""

    answers: dict = field(default_factory=dict)      # frozenset(arguments.items()) -> fixture name
    default: str | None = None
    calls: list = field(default_factory=list)
    listings: int = 0
    fail_with: str | None = None                     # a DoorError code for every call
    fail_listing: str | None = None
    tools_listed: list = field(default_factory=lambda: [LOOKUP_FEE])

    def answer(self, fixture_name: str, **arguments):
        self.answers[frozenset(arguments.items())] = fixture_name
        return self

    async def tools(self, *, correlation):
        from assistant.door import DoorError, Tool
        self.listings += 1
        if self.fail_listing:
            raise DoorError(self.fail_listing)
        return [Tool(**tool) for tool in self.tools_listed]

    async def call(self, name, arguments, *, context, correlation):
        from assistant.door import DoorError
        self.calls.append({"name": name, "arguments": dict(arguments), "context": dict(context),
                           "correlation": correlation})
        if self.fail_with:
            raise DoorError(self.fail_with)
        found = self.answers.get(frozenset(arguments.items()), self.default)
        if found is None:
            raise AssertionError(f"the fake door has no answer for {sorted(arguments)}")
        return fixture(found)


def settings(**over):
    from assistant.settings import Settings
    base = dict(api_token=API_TOKEN, door_url="http://door.test/mcp", token_url="http://auth.test/v1/token",
                client_id="assistant-host", client_secret="host-secret-for-tests")
    return Settings(**{**base, **over})


async def run(messages, model, door, **over):
    """One turn through the loop. Returns every event, in order."""
    from assistant.loop import run_turn
    from assistant.skill import load_profile

    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    events = []
    async for event in run_turn(messages, profile=load_profile("customer-app"), country=None, model=model,
                                door=door, settings=settings(**over), correlation="corr-1"):
        events.append(event)
    return events


def of(events, kind):
    return [event for event in events if event["type"] == kind]


def completed(events):
    done = of(events, "completed")
    assert len(done) == 1 and events[-1] is done[0], [e["type"] for e in events]
    return done[0]
