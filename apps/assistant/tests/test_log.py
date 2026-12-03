"""R-051, FR-R-26: the question, an argument and the prose are in no log line.

Every logger in the process is captured at DEBUG, after the host has configured logging as it
does at startup: the SDK's client logs each message it sends, and httpx2 logs each request's
URL. The turns use words that occur nowhere else.
"""
import json
import logging

import httpx2
import pytest

from assistant import log
from assistant.api import build_app
from tests.conftest import API_TOKEN, FakeDoor, ScriptedModel, call, reply, settings

pytestmark = pytest.mark.anyio
AUTH = {"authorization": f"Bearer {API_TOKEN}", "x-correlation-id": "corr-77"}
QUESTION = "Zanzibar-question: how much to send KES 3,000 to M-Pesa for Wanjiru?"
PROSE = "Prose-sentence-qq that the model wrote."
WORDS = ["Zanzibar", "Wanjiru", "M-Pesa", "3,000", "3000", "send to", "Prose-sentence", "qq", "Mula Qwerty",
         "made_up_tool", "invented_argument", "KES 15", API_TOKEN, "host-secret-for-tests"]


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
    capture, level, own = _Capture(), root.level, log.log.level
    root.addHandler(capture)
    root.setLevel(logging.DEBUG)
    log.log.setLevel(logging.DEBUG)
    yield capture.lines
    root.removeHandler(capture)
    root.setLevel(level)
    log.log.setLevel(own)


async def _post(model, door, payload=None, headers=AUTH, **over):
    app = build_app(settings(**over), model=model, door=door)
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://host.test") as http:
        payload = payload or {"messages": [{"role": "user", "content": QUESTION}], "profile": "customer-app"}
        return await http.post("/v1/assist/turns", json=payload, headers=headers)


async def test_no_question_argument_or_prose_reaches_a_log_line(lines):
    lookup = call(service="send to M-Pesa", amount_kes=3000, account_type="Mula Qwerty", invented_argument="x")
    await _post(ScriptedModel([reply(PROSE, lookup)]), FakeDoor(default="ok"))
    await _post(ScriptedModel([reply("It is KES 15. " + PROSE, lookup)]), FakeDoor(default="ok"))
    await _post(ScriptedModel([reply(PROSE, call("made_up_tool", service="send to M-Pesa"))]), FakeDoor())
    await _post(ScriptedModel([reply(PROSE)]), FakeDoor())
    await _post(ScriptedModel([reply("", lookup)]), FakeDoor(fail_with="facts_unreachable"))
    await _post(ScriptedModel([reply("", lookup)]), FakeDoor(default="not_listed"))
    await _post(ScriptedModel([reply("")]), FakeDoor(),
                headers={"authorization": "Bearer Zanzibar", "x-correlation-id": "corr-77"})
    await _post(ScriptedModel([reply("")]), FakeDoor(), payload={"messages": [{"role": "user", "content": 3000}],
                                                                 "profile": "Wanjiru"})

    text = "\n".join(lines)
    own = [line for line in lines if line.startswith("assistant ")]
    assert len(own) == 8, own
    for word in WORDS:
        assert word not in text, f"{word!r} is in a log line"
    assert ("turn correlation_id=corr-77 profile=customer-app outcome=answered model_calls=1 tool_calls=1 blocks=1 "
            "rows=1 row_ids=ke-tariff-3.2/send-within-kenya/wallet/1001-5000 args_dropped=2 calls_dropped=0 "
            "model_sentences=1 sentence_figure=0") in text
    assert "model_sentences=1 sentence_figure=1" in text
    assert "prose" not in text
    # A tool that was not listed is never called. The scripted model asks for it again, and the
    # turn ends there; and a reply with no lookup is one model call and a refusal.
    assert ("outcome=refused model_calls=2 tool_calls=0 blocks=0 rows=0 row_ids=- args_dropped=0 calls_dropped=1 "
            "model_sentences=2 sentence_figure=0 price_words=0 bound=- ended=repeated_lookup") in text
    assert "outcome=refused model_calls=1 tool_calls=0 blocks=0 rows=0 row_ids=- args_dropped=0 calls_dropped=0" in text
    assert "turn failed correlation_id=corr-77 profile=customer-app reason=facts_unreachable" in text
    assert "outcome=not_listed" in text
    assert "request refused correlation_id=corr-77 reason=unauthorized" in text
    assert "request refused correlation_id=corr-77 reason=invalid_messages" in text


async def test_an_error_inside_a_turn_is_one_failed_line_and_no_traceback_of_the_question(lines):
    class Broken:
        async def chat(self, messages, tools):
            raise RuntimeError(f"boom while reading: {messages[-1]['content']}")

    response = await _post(Broken(), FakeDoor())

    assert [json.loads(line) for line in response.text.splitlines()] == [{"type": "failed", "reason": "internal"}]
    assert "Zanzibar" not in "\n".join(lines)
    assert "assistant turn failed correlation_id=corr-77 profile=customer-app reason=internal" in lines


async def test_the_sdks_real_client_writes_no_argument_either(lines):
    """R-061: the tests above use a fake door, so the lines the SDK's client writes are never
    made in them. Here the host's own door client speaks MCP to the real door, in this process,
    with every logger captured at DEBUG."""
    from tests import test_door_client as real

    from cryptography.hazmat.primitives.asymmetric import rsa
    make = lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048)  # noqa: E731
    keys = real.H.Keys(private=make(), other=make())
    lookup = call(service="send to M-Pesa", amount_kes=3000, account_type="Mula Qwerty")
    async with real.H.running(keys) as harness:
        door, _ = real.host_door(harness, real.Auth(keys))
        response = await _post(ScriptedModel([reply(PROSE, lookup)]), door)
        token = harness.upstream.door_token

    assert [json.loads(line)["type"] for line in response.text.splitlines()] == ["block", "completed"]
    text = "\n".join(lines)
    assert any(line.startswith("tools_door tool call") for line in lines), "the real door ran"
    assert any(line.startswith("mcp.") for line in lines), "the SDK logged something, and it was captured"
    for word in [*WORDS, token]:
        assert word not in text, f"{word!r} is in a log line"


def test_a_log_line_cannot_be_forged_through_a_field():
    assert log.correlation_id("abc\nINFO forged") == "-" and log.correlation_id("x" * 65) == "-"
    events = [{"type": "block", "block": {"rows": [{"id": "ke-tariff-3.2/a/b"}, {"id": "send to M-Pesa"}, {"id": 5}]}},
              {"type": "completed", "outcome": "send to M-Pesa", "stats": {"bound": "send to M-Pesa",
                                                                           "model_calls": "send to M-Pesa"}}]
    assert log._row_ids(events) == ["ke-tariff-3.2/a/b"]


def test_the_libraries_that_write_what_must_not_be_written_are_held():
    log.configure()
    assert logging.getLogger("httpx2").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("httpcore2").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("mcp.client.streamable_http").getEffectiveLevel() >= logging.INFO
    assert logging.getLogger("mcp.server.transport_security").getEffectiveLevel() >= logging.ERROR
