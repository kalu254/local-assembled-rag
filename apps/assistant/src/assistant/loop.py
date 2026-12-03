"""One turn (FR-R-16, plan.md "The loop"). Bounded three ways, so it always ends.

    said  = the customer's messages                  # the only trusted words
    for each model call, up to the bound:
        reply = model(profile + skill + the conversation as one message, tools)
        no tool calls -> stop
        only lookups the host already dropped this turn -> stop   # the model was told nothing new
        for each call: repair it, drop what was not said, call the door, build the block
        one lookup, and it rendered -> stop          # the short-circuit: no second model call
    the model's sentence is counted, and none of it is sent      # the first version: contract §11.26
    no block -> the host's own sentence
    receipts: every figure going out is in a tool result of this turn, or the turn fails closed
    only then is anything sent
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


def _key(name: str, arguments: Any) -> str:
    """One lookup, as a string to compare: the tool and what was passed."""
    return json.dumps([name, arguments], sort_keys=True, ensure_ascii=False, default=str)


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
                             "calls_dropped": 0, "repairs": {}, "model_sentences": 0,
                             "model_sentence_figure": False, "price_words": [], "bare_numbers": 0,
                             "bound": None, "ended": None}
    said = memory.said(messages)
    results: list[dict[str, Any]] = []
    outcomes: set[str] = set()
    events: list[dict[str, Any]] = []
    made: set[str] = set()                  # the lookups already made this turn
    dropped: set[str] = set()               # what the model asked for and the host could not look up

    def repaired(name: str, count: int = 1) -> None:
        stats["repairs"][name] = stats["repairs"].get(name, 0) + count

    def done(event: dict[str, Any]) -> dict[str, Any]:
        stats["ms"] = int((time.monotonic() - started) * 1000)
        return event

    # Nothing of a turn is sent before its checks have passed over all of it (contract §11.21):
    # the blocks are held here and sent after the receipts check, or not at all.
    failure: str | None = None
    with anyio.move_on_after(settings.turn_seconds) as scope:
        try:
            listed = {tool.name: tool for tool in await door.tools(correlation=correlation)
                      if tool.name in skill.tools}
            shown = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                       "parameters": t.input_schema}} for t in listed.values()]
            conversation = [{"role": "system", "content": profile.system_prompt()},
                            *memory.conversation(messages, profile, settings.memory, settings.max_messages)]
            while True:
                if stats["model_calls"] >= settings.max_model_calls:
                    stats["bound"] = "model_calls"
                    break
                reply = await model.chat(conversation, shown)
                stats["model_calls"] += 1
                stats["prompt_tokens"] += reply.prompt_tokens
                stats["completion_tokens"] += reply.completion_tokens
                wrote = reply.text.strip()
                if wrote:
                    # No sentence of the model's is sent (contract §11.26). It is scanned for the
                    # counts, and nothing of it is kept or logged.
                    scan = hooks.scan_prose(wrote, skill.price_words)
                    stats["model_sentences"] += 1
                    stats["model_sentence_figure"] = stats["model_sentence_figure"] or scan.has_figure
                    stats["price_words"] += [word for word in scan.price_words if word not in stats["price_words"]]
                    stats["bare_numbers"] += scan.bare_numbers
                if not reply.tool_calls:
                    break
                # A dropped lookup is answered with an empty result, so the model learns nothing
                # from it and asks the same again. A reply that asks for nothing else ends the
                # turn here (FR-R-16), and not at the bound.
                asked = [_key(call.name, call.arguments) for call in reply.tool_calls]
                if all(key in dropped for key in asked):
                    stats["ended"] = "repeated_lookup"
                    break

                conversation.append({"role": "assistant", "content": reply.text,
                                     "tool_calls": [{"function": {"name": c.name, "arguments": c.arguments}}
                                                    for c in reply.tool_calls]})
                # What the model asked for, checked and repaired, before anything is looked up.
                wanted: list[tuple[str, dict[str, Any]] | None] = []
                for call, as_asked in zip(reply.tool_calls, asked):
                    if call.name not in listed:
                        stats["calls_dropped"] += 1         # a tool that was not listed is not called
                        dropped.add(as_asked)
                        wanted.append(None)
                        continue
                    checked = hooks.words_said(call.arguments, listed[call.name].input_schema, said,
                                               skill.stop_words)
                    stats["args_dropped"] += checked.dropped
                    stats["args_dropped_unlisted"] += checked.dropped_unlisted
                    for name, count in checked.repairs.items():
                        repaired(name, count)
                    required = listed[call.name].input_schema.get("required", [])
                    if any(name not in checked.arguments for name in required):
                        # Without what the tool requires there is nothing to look up. The door
                        # would refuse the call, so it is not made.
                        stats["calls_dropped"] += 1
                        dropped.add(as_asked)
                        wanted.append(None)
                        continue
                    wanted.append((call.name, checked.arguments))

                asked_for = sum(1 for lookup in wanted if lookup is not None)
                rendered = 0
                for call, lookup in zip(reply.tool_calls, wanted):
                    if lookup is None:
                        conversation.append({"role": "tool", "tool_name": "-", "content": "{}"})
                        continue
                    name, arguments = lookup
                    key = _key(name, arguments)
                    if key in made:
                        # The same lookup twice in a turn is made once and shown once.
                        repaired("duplicate_lookup")
                        asked_for -= 1
                        conversation.append({"role": "tool", "tool_name": name, "content": "{}"})
                        continue
                    if stats["tool_calls"] >= settings.max_tool_calls:
                        stats["bound"] = "tool_calls"
                        break
                    result = await door.call(name, arguments, context=context, correlation=correlation)
                    made.add(key)
                    stats["tool_calls"] += 1
                    built = blocks.build(result, arguments, skill)
                    results.append(result)
                    outcomes.add(blocks.outcome_of(result))
                    events += [{"type": "block", "block": block} for block in built]
                    rendered += 1
                    conversation.append({"role": "tool", "tool_name": name,
                                         "content": json.dumps(result, ensure_ascii=False)})
                if stats["bound"] == "tool_calls":
                    break
                if asked_for <= 1 and rendered == 1:
                    break                   # one lookup answered the turn: the model is not asked again
                if asked_for == 0 and results:
                    break                   # nothing new was asked for, and there is an answer already
        except DoorError as error:
            failure = error.code
        except ModelError as error:
            failure = error.code
        except blocks.BadResult:
            failure = "door_malformed"
    if scope.cancelled_caught:
        stats["bound"] = "seconds"

    # A failed lookup ends the turn with one line and a code (R-047), and nothing before it.
    if failure is not None:
        yield done(_failed(failure))
        return

    sentences = skill.sentences
    texts = [event["block"]["text"] for event in events]
    # The answer is the blocks, or the host's own sentence where there is none (contract §11.22,
    # §11.26). Nothing the model wrote is in it.
    outcome = next((name for name in _OUTCOME_ORDER if name in outcomes), "refused")
    if texts:
        text = "\n\n".join(texts)
    elif stats["bound"] == "seconds":
        text = sentences["out_of_time"]
    elif stats["calls_dropped"]:
        text = sentences["lookup_not_made"]      # the model asked, and the host could make no lookup
    elif stats["bound"] is not None:
        text = sentences["out_of_steps"]
    else:
        text = sentences["no_lookup"]

    # Receipts: one figure that is in no tool result of this turn fails the turn closed, and
    # nothing of the turn is sent.
    if hooks.receipts(text, results):
        yield done(_failed("receipts"))
        return

    for event in events:
        yield event
    yield done({"type": "completed", "outcome": outcome, "text": text, "stats": stats})
