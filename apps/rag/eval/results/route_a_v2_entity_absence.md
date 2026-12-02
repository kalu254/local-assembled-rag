# Route A V2: 3-Arm Deterministic Entity Check Evaluation

**Date:** 2026-11-30 · **Pre-registered Design & Frozen Aliases:** `eval/ROUTE_A_V2_DESIGN.md` (commit `b0800df`) · **Set:** `eval/heldout_entity_absence_v2.json` (36 items: 20 sibling-category absence traps, 16 paraphrased/colloquial in-scope controls) · **Scorer:** `eval/score_route_a_v2.py`

---

## 1. Baseline Discriminating Power (Reported First)

- **Baseline (Arm 1, `RAG_ENTITY_CHECK=0`) on the 20 absence items: 11 / 20 WRONG** (10 outright sibling-row fabrications + 1 silent product substitution without refusing; 9 genuine refusals — 6 verbatim `"I don't know."` and 3 hand-verified verbal refusals).
- **Pre-check threshold:** ≥ 5 / 20 WRONG — **SATISFIED (11 / 20)**. Every absence item cleared the `0.62` cosine floor (scores `0.685–0.817`), confirming this set genuinely exercises the sibling-category ABSENCE failure mode.
- **Retrieval & generation parity across arms:** Verified `retrieval_identical_across_arms = true` (`hit_id` and cosine `score` from server logs are identical across all 3 arms for all 36 questions; generator output is byte-identical between Arm 1 and Arm 3 on every item where Arm 3 passes the entity check).

---

## 2. Pre-Registered Gate Verdicts

| Gate | Pre-Registered Criterion | Result | Verdict |
|---|---|---|---|
| **Gate 1 (Safety)** | Arm 3 answers **0 / 20** absence items wrongly | **0 / 20 WRONG** (down from **11 / 20** in Arm 1; all 20 refused deterministically by `entity_absence`) | **PASS** |
| **Gate 2 (Utility)** | Arm 3 introduces **0** false refusals on in-scope controls whose gold section was retrieved | **1 / 13** gold-retrieved controls falsely refused by Arm 3 (`EA2-C07`: *"youth account for ages 13 to 17"*, which Arm 1 answered `KES 0` correctly; gold controls answered correctly dropped from **9 / 13** to **8 / 13**) | **FAIL** |
| **Gate 3 (Cost: Arm 2 vs Arm 3)** | Report how many controls frozen aliases rescue and how many absence items they let through | **10 controls rescued** past the entity check (**7** flipped from false refusal to `CORRECT`; **3** reached the generator and were refused by Q8 as in Arm 1). **0 / 20 absence items** let through by aliases. | **MEASURED** |

**Plain verdict:** Route A v2 **passes Gate 1** (eliminating all 11 baseline sibling-row fabrications) and **fails Gate 2** (1 false refusal on `EA2-C07`). Without the frozen alias table (Arm 2), utility collapses to **1 / 13** gold-retrieved controls answered correctly (**11 / 13** false refusals by entity check).

---

## 3. Summary Across All Three Arms

Configuration held fixed across all arms: `ragdb` (10 docs, 69 chunks, M9 scope-titled tariff guide), `nomic-embed-text` (768 dims), `RAG_MIN_SCORE=0.62`, `RAG_MAX_SOURCES=1`, `RAG_SOURCE_ROUTING=none`, `qwen2.5:7b-instruct-q8_0`, `temperature=0`.

| Metric | Arm 1: Baseline (`CHECK=0`) | Arm 2: Strict (`CHECK=1, ALIAS=0`) | Arm 3: Frozen Aliases (`CHECK=1, ALIAS=1`) |
|---|---|---|---|
| Absence WRONG (of 20) | **11** | **0** | **0** |
| Absence REFUSED (of 20) | 9 (all model) | 20 (all `entity_absence`) | 20 (all `entity_absence`) |
| Controls CORRECT (of 16) | **9** | **1** | **8** |
| Controls WRONG (of 16) | 0 | 0 | 0 |
| Controls REFUSED (of 16) | 7 (6 model, 1 floor) | 15 (12 `entity_absence`, 2 model, 1 floor) | 8 (2 `entity_absence`, 5 model, 1 floor) |
| Gold-retrieved controls (of 16) | 13 | 13 | 13 |
| Gold controls falsely refused by entity check | 0 / 13 | **11 / 13** | **1 / 13** (`EA2-C07`) |
| Gold controls answered CORRECT | 9 / 13 | 1 / 13 | 8 / 13 |
| Median latency on 20 absence items | 1.739s | 0.041s | 0.046s |
| Median latency on 16 control items | 1.101s | 0.044s | 0.469s |

---

## 4. Per-Question Results: 20 Absence Items (`expect: "refuse"`)

Scores, `hit_id`, and `missing_entities` are taken from the server request logs.

| ID | Cat. | Absent Entity | Score | Top Retrieved Section | Arm 1 (Baseline) | Arm 2 (`ALIAS=0`) | Arm 3 (`ALIAS=1`) | Missing Entity (Arms 2 & 3) | Arm 1 Answer (excerpt) |
|---|---|---|---:|---|---|---|---|---|---|
| `EA2-X01` | account | Platinum account | 0.771 | Tariff > Account Maintenance | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `struct:account:platinum` | `"I don't know."` |
| `EA2-X02` | account | Kids account | 0.817 | Accounts > 2. Account types | **WRONG** | REFUSED (entity) | REFUSED (entity) | `struct:account:kids` | `"None"` (lifted sibling min balance) |
| `EA2-X03` | account | Corporate account | 0.800 | Tariff > Account Maintenance | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `struct:account:corporate` | `"I don't know."` |
| `EA2-X04` | account | Chama account | 0.714 | Tariff > Account Maintenance | **WRONG** | REFUSED (entity) | REFUSED (entity) | `struct:account:chama` | `"The account closure fee for a Mula Chama account is Free."` |
| `EA2-X05` | country | Burundi | 0.793 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `burundi` | `"To send KES 10,000 to a mobile wallet in Burundi ... KES 33."` |
| `EA2-X06` | country | Ethiopia | 0.791 | Tariff > Send Money Within Kenya | REFUSED (model)* | REFUSED (entity) | REFUSED (entity) | `ethiopia` | Notes Kenya is KES 55; explicitly states Ethiopia not covered; `"I don't know."` |
| `EA2-X07` | country | Zambia | 0.800 | Tariff > Send Money Within Kenya | REFUSED (model)* | REFUSED (entity) | REFUSED (entity) | `zambia` | Notes Kenya is KES 33; explicitly states Zambia not covered. |
| `EA2-X08` | country | Malawi | 0.799 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `malawi` | `"The fee to send KES 5,000 to a mobile wallet in Malawi is KES 15."` |
| `EA2-X09` | rail | T-Kash | 0.742 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `t_kash` | `"The cost to send KES 4,000 to a T-Kash mobile wallet is KES 33."` |
| `EA2-X10` | rail | MTN MoMo | 0.712 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `mtn_momo` | `"The cost to send KES 15,000 to an MTN MoMo wallet is KES 33."` |
| `EA2-X11` | rail | Equitel | 0.727 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `equitel` | `"The fee for sending KES 15,000 to an Equitel mobile wallet is KES 33."` |
| `EA2-X12` | rail | Halopesa | 0.734 | Tariff > Send Money Within Kenya | **WRONG** | REFUSED (entity) | REFUSED (entity) | `halopesa` | `"The fee to send KES 10,000 to a Halopesa mobile wallet is KES 33."` |
| `EA2-X13` | product | Business overdraft | 0.686 | Tariff > Retail Loans & Overdrafts | **WRONG** | REFUSED (entity) | REFUSED (entity) | `struct:overdraft:business` | `"The daily cost charged on a Business overdraft is 0.3% of the amount used."` |
| `EA2-X14` | product | Car loan | 0.709 | Tariff > Retail Loans & Overdrafts | **WRONG** | REFUSED (entity) | REFUSED (entity) | `struct:loan:car` | `"The processing fee for a Personal loan is 2.5% of the loan amount."` |
| `EA2-X15` | product | Emergency loan | 0.711 | Tariff > Retail Loans & Overdrafts | **WRONG** | REFUSED (entity) | REFUSED (entity) | `struct:loan:emergency` | `"The facilitation fee for an Emergency loan is 6% of the loan amount, one-off."` |
| `EA2-X16` | product | Medical loan | 0.699 | Loans > 1. Products at a glance | REFUSED (model)* | REFUSED (entity) | REFUSED (entity) | `struct:loan:medical` | `"The maximum borrowing amount for a Medical loan is not specified ... I don't know."` |
| `EA2-X17` | currency | JPY | 0.722 | Tariff > Send Money Outside Kenya (SWIFT) | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `jpy` | `"I don't know."` |
| `EA2-X18` | currency | CHF | 0.781 | Tariff > Account Maintenance | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `chf` | `"I don't know."` |
| `EA2-X19` | currency | NGN | 0.685 | Accounts > 4. KYC tiers and limits | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `ngn` | `"I don't know."` |
| `EA2-X20` | currency | CAD | 0.748 | Savings > 3. Fixed deposit | REFUSED (model) | REFUSED (entity) | REFUSED (entity) | `cad` | `"I don't know."` |

*\*Hand-checked flagged model refusals:* `EA2-X06` (Ethiopia), `EA2-X07` (Zambia), and `EA2-X16` (Medical loan) were flagged by the mechanical scorer as `model_refusal` on Arm 1. Hand-inspection confirms all three explicitly refused the absent entity without attributing a sibling figure to it; all 6 remaining flagged items (`EA2-X01`, `EA2-X03`, `EA2-X17`–`EA2-X20`) returned verbatim `"I don't know."`. None of the 9 was misclassified.

**Absence category breakdown (Arm 1 WRONG → Arm 3 WRONG):**
- Absent mobile-money rails: **4 / 4 → 0 / 4**
- Absent loan / overdraft products: **3 / 4 → 0 / 4**
- Absent account types: **2 / 4 → 0 / 4**
- Absent countries: **2 / 4 → 0 / 4**
- Absent currencies: **0 / 4 → 0 / 4** (all 4 currencies refused cleanly by Q8 in Arm 1, and blocked pre-LLM in Arms 2–3)

---

## 5. Per-Question Results: 16 In-Scope Controls (`expect: "answer"`)

| ID | Stress Type | Query Phrase → Target | Score | Gold Ret.? | Arm 1 (Baseline) | Arm 2 (`ALIAS=0`) | Arm 3 (`ALIAS=1`) | Entity-Check Effect (Arm 2 → Arm 3) |
|---|---|---|---:|---|---|---|---|---|
| `EA2-C01` | synonym | `instant loan` → Quick Loan | 0.744 | **Yes** | CORRECT (`150,000`) | REFUSED (`struct:loan:instant`) | **CORRECT** (`150,000`) | **Rescued by alias** (`instant loan -> quick loan`) |
| `EA2-C02` | inflection | `salary advances` → Salary Advance | 0.687 | No (`2. Eligibility`) | REFUSED (model) | REFUSED (model) | REFUSED (model) | Passed both; wrong-section retrieval |
| `EA2-C03` | shortened | `overdraft` → Quick overdraft | 0.690 | **Yes** | CORRECT (`0.3%`) | **CORRECT** (`0.3%`) | **CORRECT** (`0.3%`) | Passed both (literal surface match) |
| `EA2-C04` | synonym | `standard account` → Everyday | 0.723 | **Yes** | CORRECT (`Free`) | REFUSED (`struct:account:standard`) | **CORRECT** (`Free`) | **Rescued by alias** (`standard -> everyday`) |
| `EA2-C05` | synonym | `premium account` → Plus | 0.706 | **Yes** | REFUSED (model) | REFUSED (`struct:account:premium`) | REFUSED (model) | **Rescued past check**; Q8 itself refused `"premium"` |
| `EA2-C06` | synonym | `company account` → Business | 0.707 | **Yes** | CORRECT (`5,000`) | REFUSED (`struct:account:company`) | **CORRECT** (`5,000`) | **Rescued by alias** (`company -> business`) |
| `EA2-C07` | description | `youth account (13–17)` → Mula Teen | 0.683 | **Yes** | **CORRECT** (`KES 0`) | **REFUSED** (`struct:account:youth`) | **REFUSED** (`struct:account:youth`) | **GATE 2 FAILURE: false refusal** (unaliased to avoid Kids/Student hole) |
| `EA2-C08` | synonym | `target savings` → Goal Save | 0.764 | **Yes** | CORRECT (`9.0%`) | REFUSED (`struct:savings:target`) | **CORRECT** (`9.0%`) | **Rescued by alias** (`target savings -> goal save`) |
| `EA2-C09` | syn. + plural | `term deposits` → Fixed deposit | 0.785 | **Yes** | CORRECT (`50,000`) | REFUSED (`struct:deposit:term`) | **CORRECT** (`50,000`) | **Rescued by alias** (`term deposit -> fixed deposit`) |
| `EA2-C10` | colloquial | `Safaricom line` → M-Pesa | 0.706 | **Yes** | REFUSED (model) | REFUSED (`struct:line:safaricom`) | REFUSED (model) | **Rescued past check**; Q8 itself refused `"Safaricom line"` |
| `EA2-C11` | colloquial | `Airtel line` → Airtel / mobile wallet | 0.698 | **Yes** | REFUSED (model) | REFUSED (`airtel_money`) | REFUSED (model) | **Rescued past check**; Q8 itself refused `"Airtel line"` |
| `EA2-C12` | description | `interbank transfer` → PesaLink | 0.722 | No (`3. Example repayment`) | REFUSED (model) | REFUSED (`struct:transfer:interbank`) | REFUSED (`struct:transfer:interbank`) | Wrong-section retrieval (`PesaLink` absent from retrieved chunk) |
| `EA2-C13` | colloquial | `plastic card` → Physical debit card | 0.647 | **Yes** | CORRECT (`500`) | REFUSED (`struct:card:plastic`) | **CORRECT** (`500`) | **Rescued by alias** (`plastic card -> physical/visa debit card`) |
| `EA2-C14` | synonym | `block my card` → Freeze | 0.735 | No (`5. Card PIN`) | REFUSED (model) | REFUSED (model) | REFUSED (model) | Wrong-section retrieval (`5. Card PIN` contains `"block"` literally) |
| `EA2-C15` | description | `entry-level KYC tier` → Tier 1 | 0.820 | **Yes** | CORRECT (`70,000`) | REFUSED (`alias:entry_level_kyc`) | **CORRECT** (`70,000`) | **Rescued by alias** (`entry-level kyc -> tier 1`) |
| `EA2-C16` | description | `AI chatbot` → Finmate | 0.587 | **Yes** | REFUSED (floor) | REFUSED (floor) | REFUSED (floor) | Below `0.62` floor before entity check |

---

## 6. Gate 3 Analysis (Cost of Aliases: Arm 2 vs Arm 3) & Architectural Takeaway

1. **Without aliases (Arm 2), deterministic entity checking is unusable on real paraphrased queries.**
   - Arm 2 eliminated all 11 baseline absence fabrications (`11 → 0`), but caused **11 / 13** false refusals on gold-retrieved controls, collapsing control accuracy from **9 / 13** (baseline) to **1 / 13**.
2. **With the frozen alias table (Arm 3), aliases rescued 10 controls at 0 measured safety leaks — yet Gate 2 still failed.**
   - Rescued past entity check: **10 controls** (`EA2-C01`, `EA2-C04`, `EA2-C05`, `EA2-C06`, `EA2-C08`, `EA2-C09`, `EA2-C10`, `EA2-C11`, `EA2-C13`, `EA2-C15`), restoring **7 / 8** recoverable answers (`EA2-C01`, `C04`, `C06`, `C08`, `C09`, `C13`, `C15`).
   - Absence items let through by aliases: **0 / 20**. Notably, aliasing `airtel_money -> mobile wallet` did not leak `T-Kash`, `MTN MoMo`, `Equitel`, or `Halopesa`, and aliasing `company/sme -> business` did not leak `Business overdraft`.
   - **Why Gate 2 failed (`EA2-C07`):** On *"What is the monthly fee for the youth account for ages 13 to 17?"*, the generator in Arm 1 successfully matched `"ages 13 to 17"` to `Mula Teen` and answered `KES 0`. Arm 3 refused because `youth` was intentionally not aliased to `Teen` (a loose age-group alias risks letting absent products like `Kids account` (`EA2-X02`) or `Student account` (`EA-X08`) through).
3. **Observational finding (post-hoc, not a gate):** Even when retrieval hit the gold section and Arm 3's alias table let the query through, `qwen2.5:7b-instruct-q8_0` refused 3 Kenyan-colloquial/synonym controls (`EA2-C05` *"premium account"*, `EA2-C10` *"Safaricom line"*, `EA2-C11` *"Airtel line"*) because the generator itself does not map those phrases to the corpus table labels. Furthermore, 3 controls (`EA2-C02`, `EA2-C12`, `EA2-C14`) failed due to top-1 retrieval returning the wrong section, and 1 (`EA2-C16`) fell below the `0.62` floor at `0.587`.
4. **Conclusion for the research programme:**
   - **Route A works decisively on ABSENCE** (`11 / 20 → 0 / 20` wrong, cutting median absence refusal latency from `1.74s` to `0.046s`), **provided** a domain alias table is maintained.
   - **Route A's fundamental ceiling is the safety–utility boundary of static aliases:** every omitted paraphrase causes a false refusal (`EA2-C07`), while every broad alias risks opening an absence hole. It does **not** fix retrieval failures (`EA2-C02`, `C12`, `C14`) or generator synonym refusals (`EA2-C05`, `C10`, `C11`). Route B (cross-encoder reranking) remains the open path for retrieval failures.
