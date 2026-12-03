"""R-056: the scenarios again, with the scripted model passing what the real one was seen to
pass, and the checks that follow from the build checkpoint's rulings (R-057 to R-061).

The arguments here are not tidy on purpose. They are what qwen2.5:7b-instruct-q8_0 passed on
2 December 2026, for the spec's own scenario questions and for the calibration set.
"""
import json

import pytest

from tests.conftest import FakeDoor, ScriptedModel, call, completed, of, reply, run

pytestmark = pytest.mark.anyio

Q7 = "How much is the fee to send KES 3,000 to M-Pesa?"
A7 = "To M-Pesa or other mobile wallet, KES 1,001 to 5,000: KES 15."


def door_after_repair():
    """What the fee service answers once the number is out of the name and is the amount."""
    return (FakeDoor().answer("ok", service="send", provider="M-Pesa", amount_kes=3000)
            .answer("ok", service="send to M-Pesa", amount_kes=3000)
            .answer("not_available", service="send to M-Pesa", amount_kes=80000)
            .answer("ok", service="fee", amount_kes=10))


# --- scenario 7, as the model words it -----------------------------------------------------------


async def test_7_the_amount_inside_the_services_name_becomes_the_amount():
    model = ScriptedModel([reply("", call(service="send KES 3,000", provider="M-Pesa"))])
    door = door_after_repair()
    events = await run(Q7, model, door)

    assert door.calls[0]["arguments"] == {"service": "send", "provider": "M-Pesa", "amount_kes": 3000}
    assert [e["type"] for e in events] == ["block", "completed"]
    block = events[0]["block"]
    assert block["type"] == "fee" and block["rows"][0]["fee"] == "KES 15"
    assert block["asked"]["amount"] == {"currency": "KES", "minor": 300000}
    done = completed(events)
    assert done["outcome"] == "answered" and done["stats"]["model_calls"] == 1
    assert done["stats"]["repairs"] == {"number_out_of_name": 1, "amount_from_name": 1}


# --- scenario 10, as a follow-up -----------------------------------------------------------------


@pytest.mark.parametrize("memory", ["A", "B"])
async def test_10_the_customers_figure_is_not_repeated_and_the_turn_does_not_fail(memory):
    conversation = [{"role": "user", "content": Q7}, {"role": "assistant", "content": A7},
                    {"role": "user", "content": "The fee is KES 10, right?"}]
    # The model looked up "fee" with the customer's 10 as the amount. The fee service cannot
    # place it, and says so with the customer's words in `said`.
    model = ScriptedModel([reply("", call(service="fee", amount_kes=10))])
    door = FakeDoor(default="not_listed_said_figure")
    events = await run(conversation, model, door, memory=memory)

    assert [e["type"] for e in events] == ["block", "completed"]
    assert "KES 10" not in json.dumps(events) and "10" not in completed(events)["text"]
    assert completed(events)["outcome"] == "not_listed"


# --- scenario 12, as the model words it in arrangement B ------------------------------------------


async def test_12_an_earlier_questions_lookup_asked_for_beside_the_new_one_is_made_as_well():
    """The host drops a lookup only for what FR-R-19 lists (the user, 3 December 2026). A rule
    that dropped the earlier question's lookup here was taken out. What keeps the model from
    asking for it is how the conversation is shown, and the check of that is the real model, in
    `make scenarios-live` and `make conversations-dev`."""
    conversation = [{"role": "user", "content": Q7}, {"role": "assistant", "content": A7},
                    {"role": "user", "content": "and if I send 80,000?"}]
    model = ScriptedModel([reply("", call(service="send KES 3,000 to M-Pesa", amount_kes=3000),
                                 call(service="send KES 80,000 to M-Pesa", amount_kes=80000))])
    door = door_after_repair()
    events = await run(conversation, model, door, memory="B")

    assert [c["arguments"] for c in door.calls] == [{"service": "send to M-Pesa", "amount_kes": 3000},
                                                    {"service": "send to M-Pesa", "amount_kes": 80000}]
    assert [e["block"]["type"] for e in of(events, "block")] == ["fee", "not_available"]
    done = completed(events)
    assert "earlier_question" not in done["stats"]["repairs"]
    assert set(done["stats"]["repairs"]) <= {"number_out_of_name", "duplicate_lookup"}


def test_the_rule_about_the_customers_last_message_is_gone():
    from assistant import hooks

    assert "earlier_question" not in hooks.REPAIRS and not hasattr(hooks, "uses_latest")
    assert hooks.REPAIRS == ("number_out_of_name", "amount_from_name", "word_form", "duplicate_lookup")


async def test_a_lookup_the_customer_asks_for_again_by_name_is_made():
    # The rule that was taken out dropped this one: it carries no word that is new in the last message.
    conversation = [{"role": "user", "content": "How much to send KES 3,000 to M-Pesa?"},
                    {"role": "assistant", "content": A7},
                    {"role": "user", "content": "And to send KES 80,000 to M-Pesa? And again for KES 3,000 to M-Pesa?"}]
    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=80000),
                                 call(service="send to M-Pesa", amount_kes=3000))])
    door = door_after_repair()
    await run(conversation, model, door, memory="B")

    assert [c["arguments"]["amount_kes"] for c in door.calls] == [80000, 3000]


async def test_the_same_lookup_asked_twice_is_made_once_and_shown_once():
    twice = reply("", call(service="send to M-Pesa", amount_kes=3000), call(service="send to M-Pesa", amount_kes=3000))
    model, door = ScriptedModel([twice]), door_after_repair()
    events = await run(Q7, model, door)

    assert len(door.calls) == 1 and len(of(events, "block")) == 1
    assert completed(events)["stats"]["repairs"] == {"duplicate_lookup": 1}


async def test_the_same_lookup_asked_again_on_a_later_model_call_is_not_made_again():
    first = reply("", call(service="send to M-Pesa", amount_kes=3000), call(service="invented words"))
    again = reply("", call(service="send to M-Pesa", amount_kes=3000))
    model, door = ScriptedModel([first, again]), door_after_repair()
    events = await run(Q7, model, door)

    assert len(door.calls) == 1 and len(of(events, "block")) == 1


# --- R-057: a turn is sent whole ------------------------------------------------------------------


async def test_a_turn_the_receipts_check_fails_sends_one_failed_line_and_nothing_before_it():
    # A result whose listed names hold a figure the result gives no receipt for cannot happen
    # with the real fee service; a broken one stands in for any figure with no receipt.
    door = FakeDoor(default="ok")
    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=3000))])
    from assistant import hooks

    real = hooks.receipts
    hooks.receipts = lambda text, results: [("money", 1)]
    try:
        events = await run(Q7, model, door)
    finally:
        hooks.receipts = real

    assert events == [{"type": "failed", "reason": "receipts"}]


# --- R-058: the host's own lines never repeat a figure the customer wrote ----------------------------


@pytest.mark.parametrize("fixture_name,kind", [("not_listed_said_figure", "not_listed"),
                                               ("clarify_said_figure", "clarify")])
async def test_a_said_value_that_holds_a_number_is_not_repeated(fixture_name, kind):
    model = ScriptedModel([reply("", call(service="send to M-Pesa"))])
    events = await run("How much to send KES 3,000 to M-Pesa?", model, FakeDoor(default=fixture_name))

    block = events[0]["block"]
    assert block["type"] == kind and block["said"] is None
    assert "3,000" not in block["text"] and "KES" not in block["text"]
    assert completed(events)["outcome"] == kind


# --- R-060: the model's sentence needs a lookup behind it -------------------------------------------


async def test_a_sentence_with_no_lookup_behind_it_is_not_sent():
    false = "The processing fee for a personal loan is not listed in the bank's tariff."
    events = await run("What percentage is the processing fee for a personal loan?",
                       ScriptedModel([reply(false)]), FakeDoor())

    done = completed(events)
    assert [e["type"] for e in events] == ["completed"]
    assert false not in json.dumps(events)
    assert done["outcome"] == "refused" and done["stats"]["model_sentences"] == 1
    from assistant.skill import load_profile
    assert done["text"] == load_profile("customer-app").skill.sentences["no_lookup"]


async def test_a_greeting_gets_the_hosts_sentence_too():
    events = await run("hello", ScriptedModel([reply("Hello! How can I help you today?")]), FakeDoor())

    assert [e["type"] for e in events] == ["completed"] and "How can I help" not in completed(events)["text"]


async def test_when_the_model_asked_for_a_lookup_the_host_could_not_make_the_host_says_so():
    # "replacement card" for "a new one": a different word, so the service is dropped, every time.
    model = ScriptedModel([reply("", call(service="replacement card"))])
    events = await run("My card was cancelled. Do I pay for the new one?", model, FakeDoor())

    done = completed(events)
    from assistant.skill import load_profile
    sentences = load_profile("customer-app").skill.sentences
    assert done["text"] == sentences["lookup_not_made"] != sentences["no_lookup"]
    assert done["outcome"] == "refused" and done["stats"]["calls_dropped"] >= 1


async def test_the_model_is_asked_again_after_a_dropped_argument_and_can_recover():
    model = ScriptedModel([reply("", call(service="replacement card")),
                           reply("", call(service="send to M-Pesa", amount_kes=3000))])
    events = await run(Q7, model, door_after_repair())

    assert completed(events)["outcome"] == "answered" and completed(events)["stats"]["model_calls"] == 2


# --- R-061: a turn that ends on a bound says so ------------------------------------------------------


async def test_a_turn_that_runs_out_of_time_says_so_in_a_sentence_of_its_own():
    import anyio

    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=3000))], delay=30)
    with anyio.fail_after(5):
        events = await run(Q7, model, door_after_repair(), turn_seconds=0.2)

    from assistant.skill import load_profile
    sentences = load_profile("customer-app").skill.sentences
    done = completed(events)
    assert done["stats"]["bound"] == "seconds" and done["text"] == sentences["out_of_time"]
    assert done["text"] != sentences["no_lookup"]
