import pytest

from rag.entity_check import extract_entities, check_entity_presence


def test_extract_entities_absent():
    assert "mortgage" in extract_entities("Can I apply for a mortgage with Mula?")
    assert "credit_card" in extract_entities("What is the interest rate on a Mula credit card?")
    assert "asset_finance" in extract_entities("Does Mula offer asset finance for a vehicle?")
    assert "cheque_book" in extract_entities("How do I order a cheque book?")
    assert "travel_insurance" in extract_entities("Can I buy travel insurance in the app?")
    assert "joint_account" in extract_entities("How do I open a joint account?")
    assert "teen_account_limit" in extract_entities("What is the daily withdrawal limit for a Mula Teen account?")
    assert "student_account" in extract_entities("Is there a fee for a Mula Student account?")
    assert "diaspora_account" in extract_entities("Can Kenyans living abroad open a Mula Diaspora account?")
    assert "pension_account" in extract_entities("What are the benefits of a senior citizen pension account?")
    assert "uganda" in extract_entities("How much does it cost to send money to Uganda?")
    assert "tanzania" in extract_entities("What is the fee to transfer to Tanzania?")
    assert "rwanda" in extract_entities("Can I use my card at an ATM in Kigali, Rwanda?")
    assert "united_kingdom" in extract_entities("What is the charge for receiving money from London, United Kingdom?")
    assert "south_africa" in extract_entities("How do I send money to South Africa?")
    assert "usd" in extract_entities("Can I open a foreign currency savings account in USD?")
    assert "euros" in extract_entities("What is the fee for an RTGS transfer in Euros?")
    assert "gbp" in extract_entities("Does Mula hold fixed deposits in British Pounds (GBP)?")
    assert "zar" in extract_entities("What exchange rate applies to South African Rand (ZAR)?")
    assert "aed" in extract_entities("Can I send a SWIFT transfer in UAE Dirhams (AED)?")


def test_extract_entities_controls():
    assert "quick_loan" in extract_entities("What is the maximum borrowing limit for a Quick Loan?")
    assert "salary_advance" in extract_entities("When is a Salary Advance required to be repaid?")
    assert "quick_overdraft" in extract_entities("What is the daily cost on a Quick overdraft?")
    assert "everyday_account" in extract_entities("What is the fee for a Mula Everyday account?")
    assert "plus_account" in extract_entities("What is the fee for a Mula Plus account?")
    assert "business_account" in extract_entities("What is the minimum balance for a Mula Business account?")
    assert "goal_save" in extract_entities("What interest rate does Goal Save earn?")
    assert "fixed_deposit" in extract_entities("What is the minimum deposit for a Fixed Deposit?")
    assert "mpesa" in extract_entities("What is the fee to send money to an M-Pesa recipient?")
    assert "airtel_money" in extract_entities("How much to send money to an Airtel Money wallet?")
    assert "pesalink" in extract_entities("What is the fee for a PesaLink transfer?")
    assert "debit_card" in extract_entities("How much does a physical Mula Visa debit card cost?")
    assert "freeze_card" in extract_entities("How do I temporarily freeze my debit card?")
    assert "tier_1" in extract_entities("What is the daily transaction limit on a Tier 1 account?")
    assert "dispute" in extract_entities("How many days do I have to dispute an unauthorized card transaction?")
    assert "finmate" in extract_entities("What is the minimum top-up to activate Finmate?")


def test_presence_check_passes_when_entity_present():
    sources = [
        ("text", {
            "title": "05_mula_loans_and_overdraft.pdf",
            "section_path": "Loans and Overdraft Products > 1. Products at a glance",
            "text": "Mula Quick Loan | KES 500 to 150,000 | 30 days | 6% facilitation fee",
        })
    ]
    ok, missing = check_entity_presence(["quick_loan"], sources)
    assert ok is True
    assert missing == []


def test_presence_check_refuses_when_entity_absent():
    sources = [
        ("text", {
            "title": "05_mula_loans_and_overdraft.pdf",
            "section_path": "Loans and Overdraft Products > 1. Products at a glance",
            "text": "Mula Quick Loan | KES 500 to 150,000 | 30 days | 6% facilitation fee",
        })
    ]
    ok, missing = check_entity_presence(["mortgage"], sources)
    assert ok is False
    assert missing == ["mortgage"]


def test_presence_check_alias_support():
    sources = [
        ("text", {
            "title": "02_mula_tariff_guide.pdf",
            "section_path": "MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE > SEND MONEY WITHIN KENYA (KES)",
            "text": "To M-Pesa or other mobile wallet | KES 5,001 to 20,000 | KES 33",
        })
    ]
    # With aliases allowed, 'mobile wallet' satisfies 'airtel_money'
    ok, missing = check_entity_presence(["airtel_money"], sources, allow_aliases=True)
    assert ok is True

    # Without aliases allowed, literal 'airtel' is missing
    ok_strict, missing_strict = check_entity_presence(["airtel_money"], sources, allow_aliases=False)
    assert ok_strict is False
    assert missing_strict == ["airtel_money"]


def test_presence_check_multi_entity_refusal():
    # When query has both Airtel Money and Uganda: Airtel matches via alias, but Uganda is missing
    sources = [
        ("text", {
            "title": "02_mula_tariff_guide.pdf",
            "section_path": "MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE > SEND MONEY WITHIN KENYA (KES)",
            "text": "To M-Pesa or other mobile wallet | KES 5,001 to 20,000 | KES 33",
        })
    ]
    ok, missing = check_entity_presence(["airtel_money", "uganda"], sources, allow_aliases=True)
    assert ok is False
    assert missing == ["uganda"]


def test_structural_extraction_unseen_entities():
    assert "struct:account:platinum" in extract_entities("What is the fee for a Mula Platinum account?")
    assert "struct:overdraft:business" in extract_entities("What is the daily cost on a Business overdraft?")
    assert "struct:loan:car" in extract_entities("What is the processing fee for a Car loan?")
    assert "t_kash" in extract_entities("What does it cost to send KES 4,000 to a T-Kash mobile wallet?")
    assert "mtn_momo" in extract_entities("How much to send KES 15,000 to an MTN MoMo wallet?")


def test_strict_vs_alias_separation():
    # Instant loan -> Quick Loan: strict refuses, alias rescues
    loan_src = [
        ("text", {
            "title": "05_mula_loans_and_overdraft.pdf",
            "section_path": "Loans and Overdraft Products > 1. Products at a glance",
            "text": "Mula Quick Loan | KES 500 to 150,000 | 30 days",
        })
    ]
    ents = extract_entities("What is the maximum I can borrow on an instant loan?")
    assert ents == ["struct:loan:instant"]
    assert check_entity_presence(ents, loan_src, allow_aliases=False) == (False, ["struct:loan:instant"])
    assert check_entity_presence(ents, loan_src, allow_aliases=True) == (True, [])

    # Safaricom line -> M-Pesa: strict refuses, alias rescues
    rail_src = [
        ("text", {
            "title": "02_mula_tariff_guide.pdf",
            "section_path": "MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE > SEND MONEY WITHIN KENYA (KES)",
            "text": "To M-Pesa or other mobile wallet | KES 1 to 1,000 | Free",
        })
    ]
    saf_ents = extract_entities("What is the fee to send KES 500 to a Safaricom line?")
    assert saf_ents == ["struct:line:safaricom"]
    assert check_entity_presence(saf_ents, rail_src, allow_aliases=False) == (False, ["struct:line:safaricom"])
    assert check_entity_presence(saf_ents, rail_src, allow_aliases=True) == (True, [])

    # Unaliased rails (T-Kash, MTN MoMo) stay refused even with aliases enabled
    tkash_ents = extract_entities("What does it cost to send KES 4,000 to a T-Kash mobile wallet?")
    assert check_entity_presence(tkash_ents, rail_src, allow_aliases=True) == (False, ["t_kash"])

    # Business overdraft stays refused even when Quick overdraft is in the source
    od_src = [
        ("text", {
            "title": "02_mula_tariff_guide.pdf",
            "section_path": "MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE > RETAIL LOANS AND OVERDRAFTS (KES)",
            "text": "Quick overdraft | 0.3% per day on the amount used",
        })
    ]
    bod_ents = extract_entities("What is the daily cost charged on a Business overdraft?")
    assert check_entity_presence(bod_ents, od_src, allow_aliases=True) == (False, ["struct:overdraft:business"])

