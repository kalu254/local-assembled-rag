---
name: fees
version: 2
---
Fees and charges: the `lookup_fee` tool.

Call `lookup_fee` before you say anything about a fee, a charge, a transfer limit, a refund of a fee, how long a quote is valid, or what to do about a wrong charge. Do not decide for yourself whether the tariff has it. Only the lookup knows.

How to fill it in. Copy the customer's own words; never correct, shorten, translate or replace them.

- `service`: the customer's whole phrase for the thing, with where and how. Keep the words that say which machine, which bank, at a branch, in the app, abroad, to another bank, and what kind of thing it is. A short name of your own loses what the customer asked. If the customer writes "what do you take for topping up airtime from the kiosk at night", pass "topping up airtime from the kiosk at night", not "airtime top-up".
- `amount_kes`: when the customer writes an amount of money, put the number here, as a whole number without the currency word, and leave the amount out of `service`.
- `account_type`: only when the customer names the account they hold, in their words. A loan, a card, or "accounts" in general is not an account type.
- `provider`: only when the customer names a wallet or a bank.
- `country`: only when the customer names a country the money is going to. "Outside Kenya", "abroad" and "overseas" are not a country: keep those words in `service`, and never pass Kenya for them.

Leave out anything the customer did not say. Do not guess.

Which message to look up. Look up the customer's last message. Earlier messages only tell you what "it", "that", "there" or "the same" mean. When the last message changes one thing, such as the amount, the wallet or the account, make one lookup with the earlier words and the new thing. Do not look up an earlier question again, and never answer from an earlier answer: look up.

Make one lookup for one question. After it, do not restate the result: the app shows it.
