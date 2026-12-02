"""R-045: the four frozen block types and their text."""
import json
import re

import pytest

from assistant import blocks, hooks
from assistant.skill import load_profile
from tests.conftest import FIXTURES, fixture

SKILL = load_profile("customer-app").skill
ALL = sorted(path.stem for path in FIXTURES.glob("*.json"))


def build(name, **arguments):
    return blocks.build(fixture(name), arguments, SKILL)


def test_a_fee_block_is_the_contracts_shape():
    [block] = build("ok", service="send to M-Pesa", amount_kes=3000)
    assert set(block) == {"type", "title", "asked", "rows", "source", "text"}
    assert set(block["rows"][0]) == {"id", "label", "fee", "figures", "conditions"}
    assert block["text"] == "To M-Pesa or other mobile wallet, KES 1,001 to 5,000: KES 15."


def test_rows_of_two_services_become_two_blocks_in_the_order_given():
    first, second = build("ok_two_services", service="send money to another bank")
    assert (first["title"], second["title"]) == ("PesaLink to another bank", "RTGS to another bank")
    assert [row["fee"] for row in first["rows"]] == ["KES 50", "Free"]
    assert first["text"].splitlines() == ["PesaLink to another bank, Up to KES 999,999: KES 50.",
                                          "PesaLink to another bank, Up to KES 999,999, Mula Plus: Free."]
    assert first["asked"]["amount"] is None


def test_no_condition_is_omitted():
    [block] = build("ok_with_condition", service="monthly maintenance", account_type="Mula Plus")
    assert block["rows"][0]["conditions"] == ["waived at KES 20,000 average balance"]
    assert block["text"].splitlines() == ["Monthly maintenance, Mula Plus: KES 150.",
                                          "Condition: waived at KES 20,000 average balance."]
    assert block["asked"]["account_type"] == "Mula Plus"


def test_a_row_with_no_label_reads_without_one():
    [block] = build("ok_percent", service="withdrawal abroad")
    assert block["text"] == "Withdrawal abroad: KES 300 + 3% foreign exchange fee."


def test_not_listed_says_what_was_said_and_what_is_listed():
    [block] = build("not_listed", service="send to mobile wallet", provider="MTN MoMo")
    assert set(block) == {"type", "field", "said", "listed", "text"}
    assert block["text"].splitlines() == ['I can\'t find "MTN MoMo" in Mula\'s tariff.',
                                          "What is listed: M-Pesa, Airtel Money, T-Kash, Equitel."]


def test_clarify_offers_the_candidates_and_needs_input_asks_for_the_field():
    [asks] = build("clarify", service="pesalnk")
    assert set(asks) == {"type", "field", "said", "candidates", "text"}
    assert asks["text"] == "Did you mean PesaLink to another bank?"
    [needs] = build("needs_input", service="send money")
    assert needs["type"] == "clarify" and needs["candidates"] == [] and needs["field"] == "amount"
    assert needs["text"] == "I need the amount to look that up."


def test_not_available_uses_the_owners_sentence_where_there_is_one():
    [capped] = build("not_available", service="send to M-Pesa", amount_kes=80000)
    assert set(capped) == {"type", "reason_code", "reason", "rows", "text"}
    assert capped["text"] == fixture("not_available")["reason"]


def test_not_available_uses_the_hosts_sentence_where_the_reason_is_null_or_a_heading():
    [heading] = build("outside_scope", service="send to mobile wallet", country="Uganda")
    assert heading["reason"] == "SEND MONEY WITHIN KENYA (KES)"
    assert heading["text"] == SKILL.sentences["not_available"]["outside_scope"]
    [null] = build("not_available_no_reason", service="PesaLink", amount_kes=1000000)
    assert null["reason"] is None
    assert null["text"].splitlines() == [SKILL.sentences["not_available"]["amount_out_of_range"],
                                         SKILL.sentences["not_available_rows"],
                                         "PesaLink to another bank, Up to KES 999,999: KES 50."]


@pytest.mark.parametrize("name", ALL)
def test_every_figure_in_a_blocks_text_is_in_its_own_result(name):
    for block in blocks.build(fixture(name), {}, SKILL):
        assert hooks.receipts(block["text"], [fixture(name)]) == []


@pytest.mark.parametrize("bad", [{}, {"outcome": "ok"}, {"outcome": "ok", "rows": []}, {"outcome": "maybe"},
                                 {"outcome": "not_available"}, {"outcome": "needs_input"},
                                 {"outcome": "ok", "rows": [{"service": "x"}]}])
def test_a_result_that_is_not_a_typed_outcome_builds_nothing(bad):
    with pytest.raises(blocks.BadResult):
        blocks.build(bad, {}, SKILL)


# --- the host's own sentences --------------------------------------------------------------------


def _sentences(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _sentences(value)


def test_no_sentence_of_the_hosts_holds_a_figure():
    """A template that held one would be composing a figure. Every figure comes from a row."""
    for sentence in _sentences(SKILL.sentences):
        assert hooks.figures_in(sentence) == [], sentence
        assert not re.search(r"\d", sentence), sentence


def test_the_profile_and_the_skill_hold_no_figure_and_no_name_from_the_tariff():
    profile = load_profile("customer-app")
    text = profile.system_prompt() + json.dumps(SKILL.sentences)
    assert hooks.figures_in(text) == []
    for name in ("M-Pesa", "Airtel", "T-Kash", "Equitel", "PesaLink", "RTGS", "SWIFT", "Mula Plus",
                 "Mula Everyday", "Mula Business", "MoMo"):
        assert name.lower() not in text.lower(), name


def test_every_reason_code_of_the_contract_has_a_sentence():
    for code in ("over_cap", "outside_scope", "amount_out_of_range", "provider_not_supported", "_other"):
        assert SKILL.sentences["not_available"][code]


def test_a_label_that_only_repeats_the_services_name_is_not_said_twice():
    from assistant import render

    row = {"label": "Lost, stolen or damaged", "fee": "KES 700", "conditions": []}
    assert render.fee("Card replacement (lost, stolen or damaged)", [row], SKILL) == \
        "Card replacement (lost, stolen or damaged): KES 700."
    other = {"label": "Unrecognised transaction (fraud)", "fee": "Free", "conditions": []}
    assert render.fee("Card replacement (lost, stolen or damaged)", [other], SKILL) == \
        "Card replacement (lost, stolen or damaged), Unrecognised transaction (fraud): Free."


def test_section_headings_are_not_read_out_as_what_is_listed():
    from assistant import render

    listed = ["MULA VISA DEBIT CARDS AND ATMs (KES)", "SEND MONEY WITHIN KENYA (KES)", "M-Pesa", "PesaLink to another bank"]
    assert render.not_listed("hello", listed, SKILL).splitlines()[1] == "What is listed: M-Pesa, PesaLink to another bank."
    assert render.not_listed("hello", listed[:2], SKILL) == 'I can\'t find "hello" in Mula\'s tariff.'
