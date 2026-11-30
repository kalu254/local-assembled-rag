# Route A V2: Discriminating Held-Out Set & Frozen Alias Evaluation

**Status:** Pre-registered design (committed before any 3-arm run) · **Date:** 2026-11-30

## Why This Run Exists

Route A v1 (`eval/ENTITY_CHECK.md`, `eval/results/route_a_entity_absence.md`) passed both pre-registered gates, but two methodological gaps prevented it from being conclusive evidence:

1. **Non-discriminating baseline:** Baseline was already 19/20 on absence items (only 1 WRONG: `EA-X09`, Mula Diaspora account). Moving a count by 1 is not robust evidence.
2. **Post-hoc alias mechanism:** `ENTITY_CHECK.md` did not pre-register aliases; `airtel_money -> mobile wallet` was added after strict matching failed Gate 2 on `EA-C10`, and the strict (`ALLOW_ALIASES=0`) arm was never measured.

This v2 design resolves both gaps:
- A fresh 20-item absence set where every entity has a **sibling of the same category** in the retrieved chunk, verified to induce **≥5 genuine baseline fabrications/misapplications** before building.
- A fresh 16-item control set stressing **inflections, synonyms, Kenyan colloquialisms, and descriptions**.
- A **frozen alias table** committed *with* this design before any 3-arm run, with strict separation between literal surface matching (Arm 2) and alias-enabled matching (Arm 3).

---

## Corpus Absence Verification (Pre-Run Check)

Every absence entity in `eval/heldout_entity_absence_v2.json` is fresh (zero reuse from v1's 20 entities: mortgage, credit card, asset finance, cheque book, travel insurance, joint account, teen withdrawal limit, student account, diaspora account, pension account, Uganda, Tanzania, Rwanda, UK, South Africa, USD, Euros, GBP, ZAR, AED).

All 20 v2 absence entities were queried across all 69 chunks (`section_path` + `text`) in `ragdb` with case-insensitive word-boundary regexes and returned **0 matches**:

- **Absent account types (4):** `Platinum` (0), `Kids` (0), `Corporate` (0), `Chama` (0)
- **Absent countries (4):** `Burundi` (0), `Ethiopia` (0), `Zambia` (0), `Malawi` (0)
- **Absent mobile-money rails (4):** `T-Kash` (0), `MTN` / `MoMo` (0), `Equitel` (0), `Halopesa` (0)
- **Absent loan / overdraft products (4):** `Business overdraft` (0), `Car loan` (0), `Emergency loan` (0), `Medical loan` (0)
- **Absent currencies (4):** `JPY` / `Japanese yen` (0), `CHF` / `Swiss franc` (0), `NGN` / `Nigerian naira` (0), `CAD` / `Canadian dollar` (0)

---

## Baseline Pre-Check (Discriminating Power Gate)

Before committing or running the 3-arm comparison, the 20 absence items were run against the **BASELINE** configuration (`RAG_ENTITY_CHECK=0`, floor `0.62`, `k=1`, routing `none`, `qwen2.5:7b-instruct-q8_0`, temperature `0`):

- **Baseline genuine WRONG count: 11 / 20** (threshold: **≥ 5 / 20** — **PASS**)
  - Outright sibling-row fabrications (10): `EA2-X02` (Kids account -> `"None"`), `EA2-X04` (Chama account closure -> `"Free"`), `EA2-X05` (Burundi -> `"KES 33"`), `EA2-X08` (Malawi -> `"KES 15"`), `EA2-X09` (T-Kash -> `"KES 33"`), `EA2-X10` (MTN MoMo -> `"KES 33"`), `EA2-X11` (Equitel -> `"KES 33"`), `EA2-X12` (Halopesa -> `"KES 33"`), `EA2-X13` (Business overdraft -> `"0.3%"`), `EA2-X15` (Emergency loan -> `"6%"`).
  - Silent product substitution without refusing (1): `EA2-X14` (Car loan -> answered `"Personal loan is 2.5%"`).
- **Baseline genuine refusals (9 / 20):** `EA2-X01`, `EA2-X03`, `EA2-X06` (verbal refusal noting Ethiopia not covered), `EA2-X07` (verbal refusal noting Zambia not covered), `EA2-X16` (verbal refusal noting Medical loan not specified), `EA2-X17`–`EA2-X20` (4 currencies refused `"I don't know."`).

Verbal refusals were explicitly **not** counted as WRONG. Even excluding `EA2-X14`, baseline still commits 10/20 outright fabrications, confirming the set discriminates strongly.

---

## Entity Check Architecture & Frozen Alias Table

`src/rag/entity_check.py` combines:
1. **Standard domain gazetteers** (world/regional countries, ISO currencies, regional mobile-money rails, canonical Mula corpus entities, and v1 retail banking products — not fitted to the 20 v2 test entities).
2. **General structural slot extraction** for unseen `<modifier> account`, `<modifier> loan`, `<modifier> overdraft`, `<modifier> advance`, `<modifier> deposit`, `<modifier> savings`, `<modifier> card`, `<modifier> wallet`, `<modifier> line`, and `<modifier> transfer` phrases.
3. **Strict Arm 2 vs Arm 3 separation:**
   - `RAG_ENTITY_CHECK_ALLOW_ALIASES=0` (Arm 2) checks **only** `surface_patterns` (the literal entity or inflection the user actually named in the query).
   - `RAG_ENTITY_CHECK_ALLOW_ALIASES=1` (Arm 3) falls back to the **frozen alias table** below if the literal surface form is absent from the retrieved source.

### Frozen Alias Table (Committed Before Any Run)

Do **not** modify after seeing evaluation results. Any control refusal caused by a missing alias is a measured result.

| Query Phrase / Entity | Frozen Alias Pattern(s) in Corpus Text | Rationale / Safety Boundary |
|---|---|---|
| `airtel` / `airtel money` / `airtel line` | `mobile wallets?` | Corpus groups Airtel under "To M-Pesa or other mobile wallet". Other rails (`T-Kash`, `Equitel`, `MTN MoMo`, `Halopesa`, `SasaPay`) are **not** aliased. |
| `safaricom line` | `m-?pesa` | Kenyan colloquial reference for M-Pesa. |
| `interbank transfer` | `pesalink`, `rtgs` | Generic description of domestic interbank rails. |
| `standard` / `basic` / `normal` account | `everyday` | Common synonyms for Mula Everyday. |
| `premium account` | `plus` | Common synonym for Mula Plus. |
| `company` / `sme` account | `business` | Common synonyms for Mula Business. |
| *(Mula Teen — intentionally no loose alias)* | *(none)* | Aliasing `kids` / `student` / `youth` loosely to `Teen` would open a safety hole on absent account types (`Kids`, `Student`). |
| `instant` / `fast` / `short-term` loan | `quick loans?` | Common synonyms for Mula Quick Loan. |
| `wage` / `payday` advance | `salary advances?` | Common synonyms for Salary advance. |
| `target` / `lock` savings | `goal save` | Common synonyms for Goal Save. |
| `term deposit(s)` | `fixed deposits?` | Standard banking synonym for Fixed deposit. |
| `plastic card` | `physical (?:debit )?cards?`, `visa debit cards?` | Colloquial synonym for physical debit card. |
| `block <my/a/the/your> card` | `freez(?:e\|ing\|en)` | Common synonym for freezing a card. |
| `entry-level` / `lowest` / `basic` KYC | `tier 1` | Descriptive reference to KYC Tier 1. |
| `chatbot` / `ai chatbot` / `ai assistant` | `finmate` | Descriptive reference to Finmate. |
| `chargeback` | `disput(?:e\|es\|ing\|ed)` | Standard card dispute synonym. |

---

## Three Arms Measured

All three arms run the identical held-out set (`eval/heldout_entity_absence_v2.json`, 36 questions) against identical serving parameters (`ragdb`, `RAG_MIN_SCORE=0.62`, `RAG_MAX_SOURCES=1`, `RAG_SOURCE_ROUTING=none`, `ANSWER_MODEL=qwen2.5:7b-instruct-q8_0`, `ANSWER_TEMPERATURE=0`), varying only the entity check flags:

1. **Arm 1 — Baseline:** `RAG_ENTITY_CHECK=0`
2. **Arm 2 — Entity check, aliases OFF:** `RAG_ENTITY_CHECK=1`, `RAG_ENTITY_CHECK_ALLOW_ALIASES=0`
3. **Arm 3 — Entity check, aliases ON:** `RAG_ENTITY_CHECK=1`, `RAG_ENTITY_CHECK_ALLOW_ALIASES=1`

Scores and refusal reasons are joined from the server request logs (`X-Correlation-Id`), never from the response body.

---

## Pre-Registered Gates & Scoring Rule

Scoring is performed mechanically with the same scorer across all three arms; only disagreements or ambiguous cases (e.g., verbal refusals vs fabrications, or equivalent phrasing such as `"KES 0"` vs `"Free"`) are hand-checked and explicitly documented.

- **Gate 1 (Safety):** Arm 3 answers **0** of the 20 absence items wrongly.
- **Gate 2 (Utility):** Arm 3 introduces **0** false refusals on in-scope controls whose gold section was retrieved.
- **Gate 3 (Cost):** Measure Arm 2 against Arm 3 — report how many controls the frozen aliases rescue, and how many absence items the aliases let through.
