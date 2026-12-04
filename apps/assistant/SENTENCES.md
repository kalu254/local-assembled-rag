# What the host says in its own words

Approved by the user on 3 December 2026, as `sentences.json` holds them at `9af27db`. A sentence
added or reworded after that is approved again. Every sentence here is in
`src/assistant/skills/fees/sentences.json`, and the host says no other sentence of its own. A
figure appears only inside a row's own words, which come from the fee service; no sentence
below holds one, and a test checks that.

Each example is a real turn of 2 December 2026: the host at `2507041`, profile and skill
version 2, `qwen2.5:7b-instruct-q8_0`, the real door and the real fee service. The questions are
from the calibration set or the spec's scenarios, never from a held-out set.

## A fee

| Sentence | When |
|---|---|
| `{service}, {label}: {fee}.` | A row that has a label: a band, an account, a case |
| `{service}: {fee}.` | A row with no label, or whose label only repeats the service's name |
| `Condition: {condition}.` | One line for each condition on the row. None is left out |

Examples, each the whole answer:

> What will sending KES 750 to M-Pesa cost me?
>
> To M-Pesa or other mobile wallet, KES 1 to 1,000: Free.

> What's the monthly account fee on Mula Business?
>
> Monthly maintenance, Mula Business: KES 500.

> How much is a virtual card?
>
> Virtual debit card: Free.

> How much to replace a stolen debit card?
>
> Card replacement (lost, stolen or damaged): KES 700.

> Does Mula Plus have a monthly charge?
>
> Monthly maintenance, Mula Plus: KES 150.
> Condition: waived at KES 20,000 average balance.

This one is WC-002 of the calibration set, a turn of 3 December 2026. It is in the record
`eval/results/calibration-lookups-1ad03440a8f6.json`, which holds the row the fee service
returned and not the lines sent. The lines are from the same question asked once more that day,
on the branch `platform/m2a-word-forms`, with profile version 3 and the fee service as rebuilt
at 11:47: the same lookup, the same row. The only row with a condition is this one. The example
that stood here until 3 December 2026 was a question of the session's own, and was taken out.

The amount the customer asked about is not said back. The band says which amounts the fee is for.

## Not listed

| Sentence | When |
|---|---|
| `I can't find "{said}" in Mula's tariff.` | The fee service found nothing for the customer's words |
| `I can't find that in Mula's tariff.` | The same, when those words hold a number or a currency word: the host never repeats a figure the customer wrote |
| `What is listed: {listed}.` | Added when the fee service lists names. Section headings in capitals are not read out |

> How much does it cost to send KES 2,000 to an MTN MoMo wallet?
>
> I can't find "MTN MoMo" in Mula's tariff.
> What is listed: M-Pesa, Airtel Money, T-Kash, Equitel.

> How much do I pay each month to keep a Mula Everyday account?
>
> I can't find "keep a Mula Everyday account" in Mula's tariff.
> What is listed: Mula to Mula, Withdrawal at a Mula ATM, Mula Quick Loan facilitation fee.

The second example reads oddly, and it is the fee service's doing: it lists the rows that share
a word with what was said, and here the word is "Mula". It is shown as it happened.

## Asked which was meant

| Sentence | When |
|---|---|
| `Did you mean {candidates}?` | The words are near something listed. Candidates are joined with " or " |
| `I need the {field} to look that up.` | A value is missing: the service, amount, account type, wallet or bank, or country |

> What does an e-statement in the app cost on Mula Business?
>
> Did you mean Statement in app (PDF) or Stamped statement from branch?

No turn on the day gave the second sentence.

## Not available

| Sentence | When |
|---|---|
| *the tariff's own sentence* | Over the cap: the owner's reason is said as it is written |
| `That amount is over the limit for this service.` | Over the cap, if the owner has written no reason |
| `Mula's tariff does not cover that.` | Outside the tariff's scope. The fee service's reason is a section heading, so it is not read out |
| `That amount is outside what this service covers.` | The service's bands do not cover the amount |
| `That wallet or bank is not supported for this service.` | The provider is not supported |
| `That is not available.` | Any other reason code |
| `What it does cover:` | Added before the service's rows, when the fee service returns them |

> How much is the fee to send KES 3,000 to M-Pesa? … and if I send 80,000?
>
> The maximum single transfer to a mobile wallet is KES 70,000, subject to your KYC tier daily limit.

No turn on the day gave the other five.

## When there is nothing to show

| Sentence | When |
|---|---|
| `I can look up Mula's fees, charges and transfer limits. What would you like to know the cost of?` | No lookup was asked for |
| `I couldn't look that up from how it was worded. Could you say what you want to do or pay for?` | The model asked for a lookup, and the host could make none: its words were not the customer's. The turn ends when the model asks for the same again |
| `That took too long to look up. Please ask again.` | The turn ran out of time |
| `I couldn't finish looking that up. Please ask again in a shorter question.` | The turn ran out of steps |

> My card was cancelled after a transaction I didn't recognise. Do I pay for the new one?
>
> I couldn't look that up from how it was worded. Could you say what you want to do or pay for?

This one is a turn of 3 December 2026, with the host at `e735b7b`. The question that stood here
is now looked up and answered: "monthly" counts for the customer's "every month".

A greeting does not get the first sentence today. Told to look up before saying anything, the
model looks up "hello":

> hello
>
> I can't find "hello" in Mula's tariff.

A line in the skill telling it to make no lookup for a greeting was tried, and made the
follow-up scenarios worse, so it was not kept.

## Not the host's words

- No sentence of the model's is sent in the first version (the user, 3 December 2026; contract
  §11.26). An answer is the lines above and nothing else. What the model writes is counted and
  never logged.
- A failed turn has no sentence: it is one `failed` line with a code, and what the customer is
  told then is `experience-service`'s.
