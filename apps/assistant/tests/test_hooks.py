"""R-044 and R-046: the words-said check, the prose scan and the receipts check."""
import pytest

from assistant import hooks
from assistant.skill import load_profile
from tests.conftest import LOOKUP_FEE, fixture

SCHEMA = LOOKUP_FEE["input_schema"]
SKILL = load_profile("customer-app").skill


def check(arguments, *said):
    return hooks.words_said(arguments, SCHEMA, list(said), SKILL.stop_words)


# --- words said --------------------------------------------------------------------------------


def test_words_in_another_order_are_still_the_customers_words():
    said = "To M-Pesa, how much if I send KES 3,000?"
    assert check({"service": "send to M-Pesa", "amount_kes": 3000}, said).arguments == {
        "service": "send to M-Pesa", "amount_kes": 3000}


@pytest.mark.parametrize("written,amount", [("3k", 3000), ("KES 3,000", 3000), ("3000", 3000), ("3,000", 3000),
                                            ("1.5k", 1500), ("2m", 2000000), ("ksh 3000", 3000),
                                            ("3000 bob", 3000), ("KES3,000", 3000)])
def test_an_amount_matches_however_the_customer_wrote_it(written, amount):
    assert check({"service": "send", "amount_kes": amount}, f"send {written} please").arguments["amount_kes"] == amount


def test_an_invented_account_type_is_dropped():
    result = check({"service": "PesaLink", "account_type": "Mula Plus"}, "What is the PesaLink fee?")
    assert result.arguments == {"service": "PesaLink"} and result.dropped == ["account_type"]


def test_an_invented_amount_is_dropped():
    result = check({"service": "send to M-Pesa", "amount_kes": 5000}, "send 3,000 to M-Pesa")
    assert result.arguments == {"service": "send to M-Pesa"} and result.dropped == ["amount_kes"]


def test_a_spelled_out_number_is_not_handled_in_v1_so_the_amount_is_dropped():
    result = check({"service": "send to mpesa", "amount_kes": 3000}, "send three thousand to mpesa")
    assert result.arguments == {"service": "send to mpesa"}


def test_one_word_the_customer_did_not_say_drops_the_whole_argument():
    assert check({"service": "transfer to M-Pesa"}, "send money to M-Pesa").dropped == ["service"]
    assert check({"service": "send to M-Pesa wallet"}, "send money to M-Pesa").dropped == ["service"]


def test_a_hyphen_and_case_do_not_matter():
    assert check({"provider": "M-Pesa"}, "to mpesa").arguments == {"provider": "M-Pesa"}
    assert check({"provider": "MPESA"}, "to M-Pesa").arguments == {"provider": "MPESA"}
    assert check({"provider": "M-Pesa"}, "to mpesa").repairs == {}


# --- another form of a word (FR-R-19; the user, 2 December 2026) -----------------------------------


@pytest.mark.parametrize("passed,written", [
    ("M-Pesa", "send it to m pesa"),            # the same letters, spaced another way
    ("PesaLink", "by pesa link"),
    ("pesa link", "by PesaLink"),
    ("t kash", "to T-Kash"),
    ("refund", "Is the fee refunded when a transfer fails?"),
    ("withdrawal", "How much to withdraw at an ATM?"),
    ("withdraw", "ATM withdrawal abroad"),
    ("sending", "I want to send money"),
    ("fees", "what is the fee"),
    ("closing", "close my account"),
    ("transferring", "a transfer to another bank"),
    ("charges", "what do you charge"),
    ("monthly", "what do I pay every month"),   # the four of 3 December 2026 (R-074)
    ("getting", "how much to get a statement"),
    ("paying", "what do I pay for a card"),
    ("running", "what does it cost to run the account"),
    ("month", "the monthly fee"),               # and each the other way round
    ("get", "getting a statement"),
    ("pay", "paying a bill"),
    ("run", "running the account"),
    ("weekly", "what do I pay each week"),      # "-ly" off a word of time, and no other (R-078)
    ("yearly", "the fee for a year"),
    ("hourly", "is there a charge by the hour"),
    ("quarterly", "what do I pay each quarter"),
    ("fortnightly", "a statement every fortnight"),
    ("annually", "the annual fee"),
    ("daily", "how much can I send in a day"),
    ("week", "the weekly limit"),               # and each the other way round
    ("year", "the yearly fee"),
    ("hour", "an hourly charge"),
    ("quarter", "the quarterly statement"),
    ("fortnight", "a fortnightly statement"),
    ("annual", "what do I pay annually"),
    ("day", "the daily limit"),
])
def test_another_form_of_a_word_the_customer_wrote_counts_as_said_and_is_counted(passed, written):
    result = check({"service": passed}, written)
    assert result.arguments == {"service": passed} and result.repairs == {"word_form": 1}


@pytest.mark.parametrize("passed,written", [
    ("replacement card", "Do I pay for the new one?"),      # a different word, however close in meaning
    ("cash withdrawal", "take money out of an ATM"),
    ("Mula Plus", "what is the monthly fee"),
    ("personal loan", "a person asked about a loan"),
    ("statement", "what is the state of my account"),
    ("card", "my car loan"),
    # The pairs the forms of 3 December come nearest to joining (R-074).
    ("month", "my mouth"),
    ("monthly", "a moth"),
    ("only", "on the app"),
    ("early", "my ear"),
    ("apply", "the app"),
    ("reply", "a rep called"),
    ("supply", "a sup"),
    ("family", "fame"),
    ("outing", "send money out"),
    ("string", "str"),
    ("during", "the due date"),
    ("paying", "my pa"),
    ("pay", "the paying-in book is paid"),
    ("getting", "the gate"),
    ("running", "a rune or a rung"),
    ("billing", "a bil"),
    ("bill", "a bil"),
    ("passing", "a pa"),
    # "-ly" off a word that is not a word of time makes a different word, and often one the
    # tariff names (the user, 3 December 2026; R-078). Each pair both ways round.
    ("swift", "can it be done swiftly"),
    ("swiftly", "a SWIFT transfer"),
    ("virtual", "it is virtually free"),
    ("virtually", "a virtual card"),
    ("personal", "I went personally"),
    ("personally", "a personal loan"),
    ("late", "I was charged lately"),
    ("lately", "a late payment"),
    ("close", "I looked closely"),
    ("closely", "close my account"),
    ("quick", "it went quickly"),
    ("quickly", "a Quick Loan"),
    ("physical", "I was physically there"),
    ("physically", "a physical card"),
    ("first", "firstly the fee"),
    ("firstly", "my first card"),
    # The pairs the list of words of time comes nearest to joining.
    ("time", "is it paid timely"),              # a word about time, and "timely" is not a form of it
    ("timely", "how much time"),
    ("daily", "a dairy"),
    ("day", "do not dally"),
    ("daily", "a dial"),
    ("yearly", "too early"),
    ("early", "a year"),
    ("hourly", "our account"),
    ("weekly", "a wee fee"),
    ("weekly", "a weak signal"),
    ("quarterly", "a quart"),
    ("annual", "annul the transfer"),
    ("annually", "an annuity"),
    ("most", "it is mostly free"),
])
def test_a_different_word_is_still_dropped(passed, written):
    assert check({"service": passed}, written).dropped == ["service"]


def test_another_form_is_never_allowed_in_an_amount():
    assert check({"service": "send", "amount_kes": 3000}, "send 300 or 30000").dropped == ["amount_kes"]
    assert check({"service": "send", "amount_kes": 30}, "send 3,000").dropped == ["amount_kes"]


def test_small_joining_words_need_not_have_been_said():
    assert check({"service": "the fee for a stamped statement"}, "stamped statement fee?").arguments


def test_the_customers_words_come_from_every_user_message():
    result = check({"service": "send to M-Pesa", "amount_kes": 80000},
                   "How much to send 3,000 to M-Pesa?", "and if I send 80,000?")
    assert result.arguments == {"service": "send to M-Pesa", "amount_kes": 80000}


def test_an_argument_the_schema_does_not_list_is_dropped_and_only_counted():
    result = check({"service": "PesaLink", "audience": "staff", "made_up": "PesaLink"}, "PesaLink staff")
    assert result.arguments == {"service": "PesaLink"} and result.dropped == [] and result.dropped_unlisted == 2


@pytest.mark.parametrize("value", [True, 3000.5, "3000", None, ["3000"]])
def test_an_amount_that_is_not_a_whole_number_is_dropped(value):
    assert "amount_kes" not in check({"service": "send", "amount_kes": value}, "send 3000").arguments


@pytest.mark.parametrize("value", ["", "to the", 5, None, {"a": 1}])
def test_a_string_argument_that_names_nothing_is_dropped(value):
    assert "service" not in check({"service": value}, "send 5 to the bank").arguments


# --- a number inside a name (FR-R-19, contract §11.20) ---------------------------------------------
# Each case is what the real model passed for a calibration question or a scenario.


def test_a_number_in_the_services_name_with_a_provider_and_no_amount_becomes_the_amount():
    result = check({"service": "send KES 3,000", "provider": "M-Pesa"},
                   "How much is the fee to send KES 3,000 to M-Pesa?")
    assert result.arguments == {"service": "send", "provider": "M-Pesa", "amount_kes": 3000}
    assert result.repairs == {"number_out_of_name": 1, "amount_from_name": 1}


def test_a_number_in_the_name_is_taken_out_when_the_amount_is_given_as_well():
    result = check({"service": "sending KES 7,000", "amount_kes": 7000},
                   "What's the charge for sending KES 7,000 to another Mula account?")
    assert result.arguments == {"service": "sending", "amount_kes": 7000}
    assert result.repairs == {"number_out_of_name": 1}


def test_bob_beside_the_number_makes_it_money():
    result = check({"service": "sending 4500 bob to mpesa"}, "how much for sending 4500 bob to mpesa")
    assert result.arguments == {"service": "sending to mpesa", "amount_kes": 4500}


def test_a_number_in_the_middle_of_a_name_leaves_the_words_either_side():
    result = check({"service": "PesaLink KES 300000 to a different bank"},
                   "I want to PesaLink KES 300,000 to a different bank. What's the fee?")
    assert result.arguments == {"service": "PesaLink to a different bank", "amount_kes": 300000}


def test_a_bare_number_is_taken_out_of_the_name_and_does_not_become_the_amount():
    result = check({"service": "send 3000 to mpesa"}, "send 3000 to mpesa, how much?")
    assert result.arguments == {"service": "send to mpesa"}
    assert result.repairs == {"number_out_of_name": 1}


def test_a_number_the_customer_did_not_write_as_money_does_not_become_the_amount():
    # The model wrote a currency word beside it; the customer did not.
    assert check({"service": "send KES 3000"}, "send 3000 please").arguments == {"service": "send"}
    # And a number that is not the customer's at all is taken out and goes nowhere.
    assert check({"service": "send KES 5,000"}, "send KES 3,000 please").arguments == {"service": "send"}


def test_an_amount_the_call_already_carries_is_not_replaced_and_is_still_checked():
    result = check({"service": "send KES 3,000", "amount_kes": 5000}, "send KES 3,000 to M-Pesa")
    assert result.arguments == {"service": "send"} and result.dropped == ["amount_kes"]


def test_a_name_that_was_only_a_number_names_nothing_and_is_dropped():
    assert check({"service": "KES 3,000"}, "send KES 3,000").dropped == ["service"]


def test_a_number_comes_out_of_any_name_and_a_k_is_part_of_it():
    result = check({"service": "send", "provider": "M-Pesa 3k", "account_type": "Mula Plus 2"},
                   "send 3k to M-Pesa from Mula Plus")
    assert result.arguments == {"service": "send", "provider": "M-Pesa", "account_type": "Mula Plus"}


def test_a_k_or_m_that_begins_a_name_is_not_a_suffix():
    result = check({"service": "send 3000 m-pesa"}, "send KES 3000 m-pesa")
    assert result.arguments == {"service": "send m-pesa", "amount_kes": 3000}
    assert hooks.numbers_said(["send 3000 m-pesa"]) == {3000}


# --- the prose scan ----------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["The fee is KES 15.", "It costs Ksh 1,500", "that's 15 shillings", "KSh.50 only",
                                  "about 3% of it", "2.5 percent", "6 per cent, one-off", "pay 200 bob",
                                  "1,000/= is the charge", "It is KES15", "USD 5", "roughly KES 3k"])
def test_a_currency_amount_or_a_percentage_is_a_figure(text):
    assert hooks.scan_prose(text, SKILL.price_words).has_figure


@pytest.mark.parametrize("text", ["Here is what the tariff says.", "I looked that up for you.", "It is free.",
                                  "You have 3 options.", "Call 0800 720 685.", "Within 24 hours.", "Kesho asubuhi.",
                                  "The shop is open.", "sharing is fine"])
def test_other_text_is_not_a_figure(text):
    assert not hooks.scan_prose(text, SKILL.price_words).has_figure


def test_price_words_and_bare_numbers_are_counted_and_not_dropped():
    scan = hooks.scan_prose("That one is free, and the other is waived after 3 days.", SKILL.price_words)
    assert not scan.has_figure
    assert sorted(scan.price_words) == ["free", "waived"] and scan.bare_numbers == 1
    assert hooks.scan_prose("Feel carefree.", SKILL.price_words).price_words == []


# --- receipts ----------------------------------------------------------------------------------


def test_a_figure_from_a_row_is_matched_by_its_typed_entry_or_the_owners_words():
    results = [fixture("ok")]
    assert hooks.receipts("To M-Pesa or other mobile wallet, KES 1,001 to 5,000: KES 15.", results) == []


def test_a_figure_that_is_in_no_result_of_this_turn_is_unmatched():
    assert hooks.receipts("The fee is KES 33.", [fixture("ok")]) == [("money", 3300)]
    assert hooks.receipts("The fee is KES 15.", []) == [("money", 1500)]
    assert hooks.receipts("3% applies.", [fixture("ok")]) == [("percent", 3.0)]


def test_the_owners_sentence_and_a_percentage_are_receipts():
    assert hooks.receipts(fixture("not_available")["reason"], [fixture("not_available")]) == []
    assert hooks.receipts("Withdrawal abroad: KES 300 + 3% foreign exchange fee.", [fixture("ok_percent")]) == []
    assert hooks.receipts("Condition: waived at KES 20,000 average balance.", [fixture("ok_with_condition")]) == []


def test_the_customers_own_words_are_not_a_receipt():
    result = {"outcome": "not_listed", "field": "service", "said": "the KES 10 fee", "listed": [], "matched": {}}
    assert hooks.receipts('I can\'t find "the KES 10 fee" in the tariff.', [result]) == [("money", 1000)]


def test_the_same_amount_written_another_way_still_matches():
    assert hooks.receipts("KES 15.00 and Ksh 15", [fixture("ok")]) == []
