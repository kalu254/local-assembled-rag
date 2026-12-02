---
name: fees
version: 1
---
Fees and charges.

Use the `lookup_fee` tool for any question about what the bank charges, a limit on a transfer, or a refund of a fee.

Pass the customer's own words. Do not correct their spelling, translate, or replace a word with one you think is the proper name. Take the words from the customer's messages only, including earlier messages in this conversation.

- `service`: what the customer wants to do or pay for, in their words.
- `amount_kes`: only if the customer wrote an amount. Write it as a whole number.
- `account_type`, `provider`, `country`: only if the customer named one.

Leave out anything the customer did not say. Do not guess an account type, a wallet or an amount.

Make one lookup for one question. After a lookup, do not restate its result: the app shows it.
