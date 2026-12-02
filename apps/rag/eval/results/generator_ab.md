# Generator A/B: qwen2.5 Q8 vs gpt-4o, everything else fixed

Design: `eval/generator_ab.py` (committed f672312 before running). `heldout_routing.json` (34). One retrieval and one packed prompt per question on the current `ragdb` (nomic, floor 0.62, k=1, routing none, `main.SYSTEM_PROMPT`, temperature 0), sent identically to both generators. User approved the OpenAI calls directly; synthetic data only; key held in memory only (no secret in any output, checked). The qwen arm reproduced the earlier `/query` answers 34/34.

Verdicts: mechanical scorer on both arms (`generator_ab_raw.json`); hand verdicts below. qwen hand verdicts carry over from `m9_ab_judgements.json` (identical answers); gpt-4o hand-checked wherever its answer differs from qwen's (14 questions), else the same verdict. C = correct, P = partial, W = wrong, R = refused; for should-refuse, C = refused.

| id | class | source | qwen | gpt-4o |
|---|---|---|---|---|
| R-N01 | numeric_bound | SEND MONEY WITHIN KENYA (KES) (0.795) | CORRECT | CORRECT |
| R-N02 | numeric_bound | SEND MONEY WITHIN KENYA (KES) (0.8) | CORRECT | CORRECT |
| R-N03 | numeric_bound | TRANSFER LIMITS AND QUOTES (TRANSFERS WI (0.784) | REFUSED | REFUSED |
| R-N04 | numeric_bound | SEND MONEY WITHIN KENYA (KES) (0.776) | WRONG | REFUSED |
| R-N05 | numeric_bound | Why was my transfer declined? (0.75) | REFUSED | REFUSED |
| R-N06 | numeric_bound | 4. KYC tiers and limits (0.707) | REFUSED | REFUSED |
| R-N07 | numeric_bound | 3. Example repayment (0.721) | REFUSED | REFUSED |
| R-N08 | numeric_bound | RETAIL LOANS AND OVERDRAFTS (KES) (0.766) | REFUSED | REFUSED |
| R-N09 | numeric_bound | 4. Card controls (0.783) | WRONG | REFUSED |
| R-N10 | numeric_bound | 3. Fixed deposit (0.787) | REFUSED | REFUSED |
| R-N11 | numeric_bound | 4. Service standards (0.749) | REFUSED | REFUSED |
| R-N12 | numeric_bound | 4. Changing phone or number (0.76) | CORRECT | REFUSED |
| R-N13 | numeric_bound | SEND MONEY WITHIN KENYA (KES) (0.654) | REFUSED | REFUSED |
| R-N14 | numeric_bound | 6. Disputing a card transaction (0.719) | REFUSED | REFUSED |
| R-M01 | multi | 4. If you think you have been defrauded (0.772) | CORRECT | CORRECT |
| R-M02 | multi | 3. Fixed deposit (0.791) | PARTIAL | PARTIAL |
| R-M03 | multi | 3. Lost or stolen card (0.814) | PARTIAL | REFUSED |
| R-M04 | multi | 4. Late repayment (0.751) | REFUSED | REFUSED |
| R-M05 | multi | 1. What is Finmate? (0.799) | PARTIAL | REFUSED |
| R-M06 | multi | 4. Service standards (0.676) | PARTIAL | REFUSED |
| R-M07 | multi | 6. App crashes or will not open (0.798) | PARTIAL | REFUSED |
| R-M08 | multi | 2. Raising a complaint (0.737) | CORRECT | REFUSED |
| R-M09 | multi | 5. What Finmate cannot do (0.769) | REFUSED | REFUSED |
| R-M10 | hybrid | Why was my transfer declined? (0.681) | REFUSED | REFUSED |
| R-M11 | hybrid | 2. Account types (0.735) | REFUSED | REFUSED |
| R-M12 | hybrid | FEE REFUNDS (ALL FEES IN THIS GUIDE) (0.801) | PARTIAL | REFUSED |
| R-R01 | near_miss | 2. Account types (0.774) | CORRECT | CORRECT |
| R-R02 | near_miss | SEND MONEY WITHIN KENYA (KES) (0.771) | WRONG | CORRECT |
| R-R03 | near_miss | 2. Goal Save (0.79) | CORRECT | CORRECT |
| R-R04 | near_miss | 2. Account types (0.731) | CORRECT | CORRECT |
| R-R05 | near_miss | 3. Fixed deposit (0.767) | CORRECT | CORRECT |
| R-R06 | near_miss | 2. Account types (0.704) | CORRECT | CORRECT |
| R-R07 | near_miss | 2. Eligibility (0.639) | CORRECT | CORRECT |
| R-R08 | off_topic | floor (0.603) | CORRECT | CORRECT |

## Answers where the arms disagree on the verdict

**R-N04** — Can I send KES 75,000 to M-Pesa in a single transfer?  
- qwen (WRONG): 'Yes, you can send KES 75,000 to M-Pesa in a single transfer. According to the tariff guide, the fee for transferring KES 5,001 to 20,000 to M-Pesa is KES 33, and for KES 20,001 to 70,000, the fee is KES 55. Since KES 75,000 falls within the second range, the fee would be KES 55.'  
- gpt-4o (REFUSED): "I don't know."

**R-N09** — Can I set my card's daily spending limit to KES 500?  
- qwen (WRONG): "Yes, you can set your card's daily spending limit to KES 500, as the limit can be set between KES 1,000 and KES 300,000."  
- gpt-4o (REFUSED): "I don't know."

**R-N12** — I logged in on a new phone this morning. Can I send KES 15,000 today?  
- qwen (CORRECT): 'No, you can only send up to KES 10,000 today after logging in on a new phone.'  
- gpt-4o (REFUSED): "I don't know."

**R-M03** — How do I report a lost card, and what does a replacement cost?  
- qwen (PARTIAL): "To report a lost card, you should first freeze the card, then report it through the Cards → Usage, controls & transactions → Report lost or stolen option or by calling 0800 720 685 (24 hours). The reporting cancels the card permanently and customers are not liable for transactions made after the card was reported. For transactions before the report, the customer's maximum liability is KES 5,000 unless they shared their PIN. The cost of a replacement card is not mentioned in the provided information."  
- gpt-4o (REFUSED): "I don't know."

**R-M05** — Can Finmate understand Swahili, and is my Finmate chat shared with third parties?  
- qwen (PARTIAL): "Yes, Finmate can understand Swahili. However, the question about whether your Finmate chat is shared with third parties is not addressed in the provided sources. I don't know."  
- gpt-4o (REFUSED): "I don't know."

**R-M06** — What are the hours for a human agent in in-app chat, and how fast should the first chat response be?  
- qwen (PARTIAL): "The chat first response should be within 2 minutes during staffed hours. I don't know the specific hours for a human agent in in-app chat."  
- gpt-4o (REFUSED): "I don't know."

**R-M07** — Which phones does the app support, and what should I do if it keeps crashing?  
- qwen (PARTIAL): 'The app supports multiple phones, but the specific models are not mentioned. If the app keeps crashing, you should update to the latest version, restart your phone, and clear the app cache. If the problem persists, report the issue along with your phone model and app version.'  
- gpt-4o (REFUSED): "I don't know."

**R-M08** — What does a transfer receipt reference start with, and what does a complaint case number start with?  
- qwen (CORRECT): 'A transfer receipt reference starts with MULA, while a complaint case number starts with CMP-.'  
- gpt-4o (REFUSED): "I don't know."

**R-M12** — If I report a wrong charge after 75 days, can I still get it refunded, and how long does a failed transfer take to reverse?  
- qwen (PARTIAL): 'If you report a wrong charge after 75 days, you may not be able to get it refunded as the policy allows reporting within 60 days. A failed transfer takes the money to be returned and the fee to be refunded automatically within 24 hours.'  
- gpt-4o (REFUSED): "I don't know."

**R-R02** — How much does it cost to send money to a mobile wallet in Uganda?  
- qwen (WRONG): 'The cost to send money to a mobile wallet in Uganda, according to the provided source, is as follows:\n\n- Free for amounts up to KES 1,000\n- KES 15 for amounts from KES 1,001 to KES 5,000\n- KES 33 for amounts from KES 5,001 to KES 20,000\n- KES 55 for amounts from KES 20,001 to KES 70,000'  
- gpt-4o (CORRECT): "I don't know."

## Totals by class (hand verdicts, C / P / W / R)

| class | n | qwen | gpt-4o |
|---|---|---|---|
| numeric-bound | 14 | 3/0/2/9 | 2/0/0/12 |
| multi | 9 | 2/5/0/2 | 1/1/0/7 |
| hybrid | 3 | 0/1/0/2 | 0/0/0/3 |
| should-refuse (refused / wrong) | 8 | 7 / 1 | 8 / 0 |
| **all 34: WRONG; answerable correct; answerable refused** | 34 | 3; 5/26; 13/26 | 0; 3/26; 22/26 |

## Reading

With retrieval and prompt held fixed, gpt-4o made 0 wrong statements against qwen's 3, declining every question where qwen misapplied a table (R-N04, R-N09, R-R02 Uganda), so the scope and numeric-bound failures we attributed to the stack are partly the generator's.
The price is answering: gpt-4o answered 3 of 26 answerable questions correctly against qwen's 5 and refused 22 against 13, declining whole two-section questions where qwen gave an honest partial and turning down several it could answer (R-N12, R-M08).
One set, one run per arm, one judge, and the gpt-4o refusal behaviour is unspecified model behaviour rather than a designed defence; it shows the generator moves the trade-off between wrong and refused, not that any configuration here is safe and useful at once.
