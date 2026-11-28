"""Source data for the Mula tariff guide (replaces 02_mula_fees_and_charges.pdf).

SAME FACTS, NEW FORM. Every figure and every sentence below is copied verbatim from the text of
02_mula_fees_and_charges.pdf (commit 3dc001e), including its oddities ("KES 200 per month
covered" is the source cell, left as is). Nothing is corrected, added or improved.

What is new is only structure and scope marking, in the titling discipline of the Equity Bank
(Kenya) tariff guide. Each new scope claim is listed in NEW_SCOPE_CLAIMS so that none is
introduced silently.
"""

TITLE = "MULA BANK (KENYA) RETAIL PRODUCTS & SERVICES TARIFF GUIDE"

# Verbatim from the old document's front matter.
PREAMBLE = [
    "All retail fees, effective 1 October 2026",
    "Document owner: Customer Experience. Version 3.2, effective 1 October 2026.",
    "Mula Bank is a fictional bank. This document was generated as test data for a "
    "retrieval-augmented generation (RAG) system. Names, numbers, rates and fees are invented.",
    "This schedule lists every fee a retail customer can be charged. Mula never charges a fee "
    "that is not listed here. Excise duty, where it applies, is included in the amounts shown. "
    "Fees are deducted at the time of the transaction and shown before you confirm.",
]

# (title, column headers or None, rows). Titles carry their own scope.
TABLES = [
    ("ACCOUNT MAINTENANCE: MULA EVERYDAY, MULA PLUS AND MULA BUSINESS ACCOUNTS ONLY (KES)",
     ["Item", "Mula Everyday", "Mula Plus", "Mula Business"],
     [["Monthly maintenance", "Free", "KES 150 (waived at KES 20,000 average balance)", "KES 500"],
      ["Statement in app (PDF)", "Free", "Free", "Free"],
      ["Stamped statement from branch", "KES 200 per month covered", "KES 200", "KES 200"],
      ["Dormant account fee", "None", "None", "None"],
      ["Account closure", "Free", "Free", "Free"]]),
    ("SEND MONEY WITHIN KENYA (KES)",
     ["Transfer type", "Amount", "Fee"],
     [["Mula to Mula", "Any amount", "Free"],
      ["To M-Pesa or other mobile wallet", "KES 1 to 1,000", "Free"],
      ["To M-Pesa or other mobile wallet", "KES 1,001 to 5,000", "KES 15"],
      ["To M-Pesa or other mobile wallet", "KES 5,001 to 20,000", "KES 33"],
      ["To M-Pesa or other mobile wallet", "KES 20,001 to 70,000", "KES 55"],
      ["PesaLink to another bank", "Up to KES 999,999", "KES 50 (free on Mula Plus)"],
      ["RTGS to another bank", "KES 1,000,000 and above", "KES 300"]]),
    ("SEND MONEY OUTSIDE KENYA (SWIFT)",
     ["Transfer type", "Amount", "Fee"],
     [["International transfer (SWIFT)", "Any amount",
       "KES 1,500 + correspondent bank charges"]]),
    ("TRANSFER LIMITS AND QUOTES (TRANSFERS WITHIN KENYA)",
     None,
     [["Mobile wallet limit", "The maximum single transfer to a mobile wallet is KES 70,000, "
                             "subject to your KYC tier daily limit."],
      ["Quote validity", "A transfer quote in the app is valid for 120 seconds; after that the "
                         "fee and amount are re-quoted before you can confirm."]]),
    ("MULA VISA DEBIT CARDS AND ATMs (KES)",
     ["Item", "Fee"],
     [["Virtual debit card", "Free"],
      ["Physical debit card (first issue)", "KES 500"],
      ["Card replacement (lost, stolen or damaged)", "KES 700"],
      ["Withdrawal at a Mula ATM", "Free"],
      ["Withdrawal at another bank's ATM in Kenya", "KES 70"],
      ["Withdrawal abroad", "KES 300 + 3% foreign exchange fee"],
      ["Card payment abroad or in foreign currency online", "3% foreign exchange fee"],
      ["Balance enquiry at another bank's ATM", "KES 20"]]),
    ("RETAIL LOANS AND OVERDRAFTS (KES)",
     ["Item", "Fee"],
     [["Mula Quick Loan facilitation fee", "6% of the loan amount, one-off"],
      ["Personal loan processing fee", "2.5% of the loan amount"],
      ["Quick overdraft", "0.3% per day on the amount used"],
      ["Late repayment", "1% of the overdue amount per week, after a 3-day grace period"],
      ["Early repayment of personal loan", "Free"]]),
    ("FEE REFUNDS (ALL FEES IN THIS GUIDE)",
     None,
     [["Failed transfer", "If a transfer fails and the money is returned, the fee is refunded "
                          "automatically within 24 hours."],
      ["Fee charged in error", "If you were charged a fee in error, report it within 60 days "
                               "through the app (Help → Report a problem → Wrong charge) "
                               "or call 0800 720 685."],
      ["Refund amounts", "Agents can refund fees up to KES 1,000 on the call; larger amounts go "
                         "to the Billing team and are resolved within 5 business days."]]),
]

FOOTER = ("*All charges are in Kenya shillings (KES) and include excise duty where it applies | "
          "SYNTHETIC TEST CORPUS: Mula Bank is fictional and this is not a published tariff | "
          "Effective 1 October 2026")

# Every statement of scope this guide makes that the old document did not, for the report.
NEW_SCOPE_CLAIMS = [
    "Title: 'MULA BANK (KENYA)' and 'RETAIL'",
    "Account maintenance applies to Mula Everyday, Mula Plus and Mula Business ONLY",
    "The transfer bands, PesaLink and RTGS are WITHIN KENYA",
    "SWIFT is the transfer OUTSIDE KENYA",
    "The 70,000 wallet limit and the 120-second quote apply to transfers WITHIN KENYA",
    "The card fees are for MULA VISA DEBIT CARDS",
    "The loan fees are RETAIL",
    "Fee refunds cover ALL FEES IN THIS GUIDE",
    "Footer: all charges in Kenya shillings (KES)",
]
