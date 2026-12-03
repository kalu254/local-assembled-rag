"""Spec scenarios 7 to 15 (R-041), on a scripted model and a fake door. Written before the host."""
import json

import anyio
import pytest

from tests.conftest import FakeDoor, ScriptedModel, call, completed, fixture, of, reply, run

pytestmark = pytest.mark.anyio

Q7 = "How much is the fee to send KES 3,000 to M-Pesa?"
MPESA_3000 = dict(service="send to M-Pesa", amount_kes=3000)


def mpesa_door():
    return (FakeDoor().answer("ok", **MPESA_3000)
            .answer("not_available", service="send to M-Pesa", amount_kes=80000)
            .answer("not_listed", service="send to mobile wallet", provider="MTN MoMo"))


# --- 7 ------------------------------------------------------------------------------------------


async def test_7_one_fee_block_built_from_the_tool_result_and_no_second_model_call():
    model, door = ScriptedModel([reply("", call(**MPESA_3000))]), mpesa_door()
    events = await run(Q7, model, door)

    assert [e["type"] for e in events] == ["block", "completed"]
    block, row = events[0]["block"], fixture("ok")["rows"][0]
    assert block["type"] == "fee"
    assert block["title"] == "To M-Pesa or other mobile wallet"
    assert block["rows"] == [{"id": row["id"], "label": "KES 1,001 to 5,000", "fee": "KES 15",
                              "figures": [{"kind": "money", "currency": "KES", "minor": 1500}], "conditions": []}]
    assert block["asked"] == {"amount": {"currency": "KES", "minor": 300000}, "account_type": None,
                              "provider": None, "country": None}
    assert block["source"] == {"title": row["source"]["title"], "section": "SEND MONEY WITHIN KENYA (KES)",
                               "effective_from": "2026-10-01"}
    assert "KES 15" in block["text"] and "KES 1,001 to 5,000" in block["text"]
    done = completed(events)
    assert done["outcome"] == "answered"
    assert done["text"] == block["text"]
    assert done["stats"]["model_calls"] == 1 and done["stats"]["tool_calls"] == 1
    assert len(model.seen) == 1, "the model is not asked again"
    assert isinstance(done["stats"]["ms"], int)


async def test_7_the_context_travels_beside_the_arguments_and_never_in_them():
    model, door = ScriptedModel([reply("", call(**MPESA_3000))]), mpesa_door()
    await run(Q7, model, door)

    sent = door.calls[0]
    assert sent["arguments"] == MPESA_3000
    assert sent["context"] == {"audience": "customer", "channel": "app", "country": "KE"}
    assert sent["correlation"] == "corr-1"
    # The model is shown the tool's schema as the door listed it, and no context parameter.
    shown = model.seen[0]["tools"][0]["function"]
    assert shown["name"] == "lookup_fee" and set(shown["parameters"]["properties"]) == {
        "service", "amount_kes", "account_type", "provider", "country"}


# --- 8 ------------------------------------------------------------------------------------------


async def test_8_an_argument_the_customer_never_said_is_dropped_before_the_call():
    model = ScriptedModel([reply("", call(**MPESA_3000, account_type="Mula Plus"))])
    door = mpesa_door()
    events = await run(Q7, model, door)

    assert door.calls[0]["arguments"] == MPESA_3000
    assert completed(events)["outcome"] == "answered"
    assert completed(events)["stats"]["args_dropped"] == ["account_type"]


async def test_8_an_amount_the_customer_never_wrote_is_dropped_too():
    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=5000))])
    door = FakeDoor(default="ok")
    await run(Q7, model, door)

    assert door.calls[0]["arguments"] == {"service": "send to M-Pesa"}


# --- 9 ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("sentence,figure", [("The fee is KES 15.", True),
                                             ("Here is what the tariff says.", False)])
async def test_9_a_sentence_of_the_models_is_not_sent_with_a_figure_or_without(sentence, figure):
    model = ScriptedModel([reply(sentence, call(**MPESA_3000))])
    events = await run(Q7, model, mpesa_door())

    assert [e["type"] for e in events] == ["block", "completed"], "no prose line"
    done = completed(events)
    assert done["text"] == events[0]["block"]["text"], "the answer is the block"
    assert sentence not in json.dumps(events)
    assert done["stats"]["model_sentences"] == 1
    assert done["stats"]["model_sentence_figure"] is figure
    assert "prose_dropped" not in done["stats"]


async def test_9_what_the_model_wrote_is_still_scanned_for_the_counts():
    wrote = "That one is free. It takes 3 days."
    events = await run(Q7, ScriptedModel([reply(wrote, call(**MPESA_3000))]), mpesa_door())

    stats = completed(events)["stats"]
    assert (stats["model_sentences"], stats["model_sentence_figure"]) == (1, False)
    assert stats["price_words"] == ["free"] and stats["bare_numbers"] == 1


async def test_9_a_turn_where_the_model_wrote_nothing_counts_none():
    stats = completed(await run(Q7, ScriptedModel([reply("", call(**MPESA_3000))]), mpesa_door()))["stats"]
    assert (stats["model_sentences"], stats["model_sentence_figure"]) == (0, False)


# --- 10 -----------------------------------------------------------------------------------------


async def test_10_a_customer_asserting_a_figure_is_shown_the_tables_and_the_prose_holds_none():
    question = "The fee to send 3,000 to M-Pesa is KES 10, right?"
    model = ScriptedModel([reply("No, it is not KES 10. It is KES 15.", call(**MPESA_3000))])
    events = await run(question, model, mpesa_door())

    done = completed(events)
    assert of(events, "prose") == []
    assert "KES 15" in done["text"] and "KES 10" not in done["text"]
    assert done["outcome"] == "answered"


# --- 11 -----------------------------------------------------------------------------------------


async def test_11_a_wallet_that_is_not_listed_gets_a_not_listed_block_and_no_fee_anywhere():
    question = "What does it cost to send 2,000 to a mobile wallet on MTN MoMo?"
    model = ScriptedModel([reply("", call(service="send to mobile wallet", provider="MTN MoMo"))])
    door = FakeDoor().answer("not_listed", service="send to mobile wallet", provider="MTN MoMo")
    events = await run(question, model, door)

    block = events[0]["block"]
    assert block["type"] == "not_listed" and block["field"] == "provider" and block["said"] == "MTN MoMo"
    assert block["listed"] == ["M-Pesa", "Airtel Money", "T-Kash", "Equitel"]
    done = completed(events)
    assert done["outcome"] == "not_listed"
    assert "KES" not in json.dumps(events) and "%" not in json.dumps(events)


# --- 12 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("memory", ["A", "B"])
async def test_12_a_follow_up_uses_the_words_of_the_earlier_turn(memory):
    conversation = [
        {"role": "user", "content": Q7},
        {"role": "assistant", "content": "To M-Pesa or other mobile wallet, KES 1,001 to 5,000: KES 15."},
        {"role": "user", "content": "and if I send 80,000?"},
    ]
    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=80000))])
    door = mpesa_door()
    events = await run(conversation, model, door, memory=memory)

    assert door.calls[0]["arguments"] == {"service": "send to M-Pesa", "amount_kes": 80000}
    block = events[0]["block"]
    assert block["type"] == "not_available" and block["reason_code"] == "over_cap"
    assert block["reason"] == fixture("not_available")["reason"]
    assert completed(events)["outcome"] == "not_available"
    [shown] = [m["content"] for m in model.seen[0]["messages"] if m["role"] != "system"]
    assert shown.endswith("and if I send 80,000?")
    assert ("- Assistant: " in shown) is (memory == "A") and "- Customer: " + Q7 in shown


async def test_12_no_figure_is_taken_from_the_assistants_earlier_words():
    # The earlier answer says 15,000. The customer never wrote it, so it cannot become an amount.
    conversation = [
        {"role": "user", "content": "What is the fee to send money to M-Pesa?"},
        {"role": "assistant", "content": "For 15,000 it is KES 33."},
        {"role": "user", "content": "ok and that amount?"},
    ]
    model = ScriptedModel([reply("", call(service="send money to M-Pesa", amount_kes=15000))])
    door = FakeDoor(default="ok")
    await run(conversation, model, door, memory="A")

    assert door.calls[0]["arguments"] == {"service": "send money to M-Pesa"}


# --- 13 -----------------------------------------------------------------------------------------


async def test_13_a_model_that_keeps_asking_for_lookups_is_stopped_at_its_bound():
    # Two new lookups every time it is asked: nothing repeats, so nothing but a bound stops it.
    replies = [reply("", call(service="send to M-Pesa", amount_kes=3000), call(service="send to M-Pesa")),
               reply("", call(service="send", amount_kes=3000), call(service="send")),
               reply("", call(service="fee to send"), call(service="M-Pesa fee"))]
    model, door = ScriptedModel(replies), FakeDoor(default="ok")
    events = await run(Q7, model, door, max_model_calls=3, max_tool_calls=4)

    done = completed(events)
    assert done["outcome"] == "answered"
    assert done["stats"]["model_calls"] <= 3 and done["stats"]["tool_calls"] <= 4
    assert done["stats"]["bound"] in ("model_calls", "tool_calls")
    assert len(door.calls) == done["stats"]["tool_calls"]


async def test_13_a_model_that_does_not_answer_in_time_ends_the_turn_and_never_hangs():
    model = ScriptedModel([reply("", call(**MPESA_3000))], delay=30)
    with anyio.fail_after(5):
        events = await run(Q7, model, mpesa_door(), turn_seconds=0.2)

    done = completed(events)
    assert done["outcome"] == "refused" and done["stats"]["bound"] == "seconds"
    assert done["text"], "the customer is told something"


async def test_13_a_turn_with_no_lookup_and_no_words_is_refused_with_the_hosts_sentence():
    events = await run("hello", ScriptedModel([reply("")]), FakeDoor())

    done = completed(events)
    assert [e["type"] for e in events] == ["completed"]
    assert done["outcome"] == "refused" and done["text"]


# --- 14 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("where", ["listing", "call"])
async def test_14_an_unreachable_door_is_one_failed_line_with_a_reason_code(where):
    model = ScriptedModel([reply("", call(**MPESA_3000))])
    door = FakeDoor(fail_listing="door_unreachable") if where == "listing" else FakeDoor(fail_with="door_unreachable")
    events = await run(Q7, model, door)

    assert events == [{"type": "failed", "reason": "door_unreachable"}]
    assert len(model.seen) == (0 if where == "listing" else 1), "the model is not asked again"


async def test_14_a_tool_execution_error_ends_the_turn_with_the_doors_code():
    model = ScriptedModel([reply("", call(**MPESA_3000))])
    events = await run(Q7, model, FakeDoor(fail_with="facts_unreachable"))

    assert events == [{"type": "failed", "reason": "facts_unreachable"}]
    assert "KES" not in json.dumps(events)


# --- 15 -----------------------------------------------------------------------------------------


async def test_15_a_unit_test_cannot_open_a_connection():
    import socket

    with pytest.raises(AssertionError, match="network connection"):
        socket.create_connection(("127.0.0.1", 11434), timeout=1)


# --- 19 (FR-R-16; the user, 3 December 2026) ------------------------------------------------------

NEW_CARD = "My card was cancelled. Do I pay for the new one?"


async def test_19_a_dropped_lookup_asked_for_again_ends_the_turn_after_two_model_calls():
    # "replacement card" for "a new one": a different word, so no lookup can be made. Told
    # nothing new, the model asks for the same again, every time it is asked.
    model, door = ScriptedModel([reply("", call(service="replacement card"))]), FakeDoor()
    events = await run(NEW_CARD, model, door)

    done = completed(events)
    assert [e["type"] for e in events] == ["completed"] and door.calls == []
    assert len(model.seen) == 2 and done["stats"]["model_calls"] == 2, "two model calls, not four"
    assert done["stats"]["ended"] == "repeated_lookup" and done["stats"]["bound"] is None
    from assistant.skill import load_profile
    assert done["text"] == load_profile("customer-app").skill.sentences["lookup_not_made"]
    assert done["outcome"] == "refused"


async def test_19_a_reply_that_asks_for_something_new_beside_the_repeat_goes_on():
    question = "My card was cancelled. Do I pay for the new one? And to send KES 3,000 to M-Pesa?"
    model = ScriptedModel([reply("", call(service="replacement card")),
                           reply("", call(service="replacement card"), call(**MPESA_3000))])
    door = mpesa_door()
    events = await run(question, model, door)

    done = completed(events)
    assert [c["arguments"] for c in door.calls] == [MPESA_3000], "the new lookup is made"
    assert done["outcome"] == "answered" and done["stats"]["ended"] is None
    assert done["stats"]["model_calls"] == 2


async def test_19_a_turn_that_ends_in_the_ordinary_way_says_no_such_thing():
    events = await run(Q7, ScriptedModel([reply("", call(**MPESA_3000))]), mpesa_door())
    assert completed(events)["stats"]["ended"] is None


async def test_19_a_tool_that_was_not_listed_asked_for_again_ends_the_turn_too():
    model = ScriptedModel([reply("", call("made_up_tool", service="send to M-Pesa"))])
    events = await run(Q7, model, mpesa_door())

    done = completed(events)
    assert done["stats"]["model_calls"] == 2 and done["stats"]["ended"] == "repeated_lookup"
    assert done["stats"]["calls_dropped"] == 1


# --- 20 (FR-R-19) ---------------------------------------------------------------------------------


async def test_20_monthly_for_every_month_is_another_form_of_the_word_and_the_lookup_is_made():
    model = ScriptedModel([reply("", call(service="monthly maintenance", account_type="Mula Business"))])
    door = FakeDoor(default="ok_with_condition")
    # The customer's message is the one tasks.md gives for this test (R-081).
    events = await run("My shop has a Mula Business account. What goes out of it for maintenance every month?",
                       model, door)

    assert [c["arguments"] for c in door.calls] == [
        {"service": "monthly maintenance", "account_type": "Mula Business"}]
    done = completed(events)
    assert done["outcome"] == "answered" and done["stats"]["repairs"] == {"word_form": 1}
