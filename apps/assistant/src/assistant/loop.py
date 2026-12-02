"""One turn (FR-R-16, plan.md "The loop"). Bounded three ways, so it always ends.

    said  = the customer's messages                  # the only trusted words
    for each model call, up to the bound:
        reply = model(profile + skill + conversation, tools)
        no tool calls -> stop
        for each call: drop what was not said, call the door, build and emit the block
        one lookup, and it rendered -> stop          # the short-circuit: no second model call
    prose = the model's sentence, dropped whole if it holds a figure
    receipts: every figure going out is in a tool result of this turn, or the turn fails closed
"""
import json
import time
from collections.abc import AsyncIterator
from typing import Any

import anyio

from assistant import blocks, hooks, memory
from assistant.door import Door, DoorError
from assistant.model import Model, ModelError
from assistant.settings import Settings
from assistant.skill import Profile

# The first that applies (contract §5). `handoff` has no tool behind it in this iteration.
_OUTCOME_ORDER = ("handoff", "answered", "clarify", "not_available", "not_listed")


def _failed(reason: str) -> dict[str, Any]:
    return {"type": "failed", "reason": reason}


async def run_turn(messages: list[dict[str, Any]], *, profile: Profile, country: str | None, model: Model,
                   door: Door, settings: Settings, correlation: str) -> AsyncIterator[dict[str, Any]]:
    started = time.monotonic()
    skill = profile.skill
    context = {"audience": profile.audience, "channel": profile.channel,
               "country": country or settings.default_country}
    stats: dict[str, Any] = {"model_calls": 0, "tool_calls": 0, "ms": 0, "prompt_tokens": 0,
                             "completion_tokens": 0, "args_dropped": [], "args_dropped_unlisted": 0,
                             "calls_dropped": 0, "prose_dropped": False, "price_words": [],
                             "bare_numbers": 0, "bound": None}
    said = memory.said(messages)
    results: list[dict[str, Any]] = []
    outcomes: set[str] = set()
    texts: list[str] = []
    prose = ""

    def done(event: dict[str, Any]) -> dict[str, Any]:
        stats["ms"] = int((time.monotonic() - started) * 1000)
        return event

    # Collected and yielded outside the timed scope: a generator must not yield inside one.
    pending: list[dict[str, Any]] = []
    failure: str | None = None
    with anyio.move_on_after(settings.turn_seconds) as scope:
        try:
            listed = {tool.name: tool for tool in await door.tools(correlation=correlation)
                      if tool.name in skill.tools}
            shown = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                       "parameters": t.input_schema}} for t in listed.values()]
            conversation = [{"role": "system", "content": profile.system_prompt()},
                            *memory.conversation(messages, settings.memory, settings.max_messages)]
            while True:
                if stats["model_calls"] >= settings.max_model_calls:
                    stats["bound"] = "model_calls"
                    break
                reply = await model.chat(conversation, shown)
                stats["model_calls"] += 1
                stats["prompt_tokens"] += reply.prompt_tokens
                stats["completion_tokens"] += reply.completion_tokens
                prose = reply.text.strip()
                if not reply.tool_calls:
                    break

                asked_for = len(reply.tool_calls)
                rendered = 0
                conversation.append({"role": "assistant", "content": reply.text,
                                     "tool_calls": [{"function": {"name": c.name, "arguments": c.arguments}}
                                                    for c in reply.tool_calls]})
                for call in reply.tool_calls:
                    if call.name not in listed:
                        # A tool that was not listed is not called (R-047).
                        stats["calls_dropped"] += 1
                        conversation.append({"role": "tool", "tool_name": "-", "content": "{}"})
                        continue
                    if stats["tool_calls"] >= settings.max_tool_calls:
                        stats["bound"] = "tool_calls"
                        break
                    checked = hooks.words_said(call.arguments, listed[call.name].input_schema, said,
                                               skill.stop_words)
                    stats["args_dropped"] += checked.dropped
                    stats["args_dropped_unlisted"] += checked.dropped_unlisted
                    required = listed[call.name].input_schema.get("required", [])
                    if any(name not in checked.arguments for name in required):
                        # Without what the tool requires there is nothing to look up. The door
                        # would refuse the call, so it is not made.
                        stats["calls_dropped"] += 1
                        conversation.append({"role": "tool", "tool_name": call.name, "content": "{}"})
                        continue
                    result = await door.call(call.name, checked.arguments, context=context, correlation=correlation)
                    stats["tool_calls"] += 1
                    built = blocks.build(result, checked.arguments, skill)
                    results.append(result)
                    outcomes.add(blocks.outcome_of(result))
                    for block in built:
                        texts.append(block["text"])
                        pending.append({"type": "block", "block": block})
                    rendered += 1
                    conversation.append({"role": "tool", "tool_name": call.name,
                                         "content": json.dumps(result, ensure_ascii=False)})
                if stats["bound"] == "tool_calls":
                    break
                if asked_for == 1 and rendered == 1:
                    break                   # one lookup answered the turn: the model is not asked again
        except DoorError as error:
            failure = error.code
        except ModelError as error:
            failure = error.code
        except blocks.BadResult:
            failure = "door_malformed"
    if scope.cancelled_caught:
        stats["bound"] = "seconds"
        prose = ""                          # whatever the model was writing never arrived

    # A failed lookup ends the turn with one line and a code (R-047). Blocks already built are
    # not sent: a `failed` turn says nothing else.
    if failure is not None:
        yield done(_failed(failure))
        return

    for event in pending:
        yield event

    # The reply side. Prose that holds a currency amount or a percentage is dropped whole.
    if prose:
        scan = hooks.scan_prose(prose, skill.price_words)
        stats["price_words"] = scan.price_words
        stats["bare_numbers"] = scan.bare_numbers
        if scan.has_figure:
            stats["prose_dropped"] = True
            prose = ""

    outcome = next((name for name in _OUTCOME_ORDER if name in outcomes), "refused")
    if not texts and not prose:
        text = skill.sentences["refused"]
    else:
        text = "\n\n".join([*texts, *([prose] if prose else [])])

    # Receipts: one figure that is in no tool result of this turn fails the turn closed.
    if hooks.receipts(text, results):
        yield done(_failed("receipts"))
        return

    if prose:
        yield {"type": "prose", "text": prose}
    yield done({"type": "completed", "outcome": outcome, "text": text, "stats": stats})
