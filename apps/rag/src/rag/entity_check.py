"""Deterministic entity check for Route A (v1 + v2).

Extracts domain entities (products, account types, countries, currencies, transfer rails,
and structural product/account phrases) from the user query. Requires every named entity to
appear in the retrieved sources before passing the context to the generator; refuses otherwise.

Separation of strict vs alias matching (Route A v2):
- `allow_aliases=False` (Arm 2): matches ONLY `surface_patterns` (the literal entity or
  inflection named in the user's query).
- `allow_aliases=True` (Arm 3): falls back to the frozen `alias_patterns` table when a
  surface pattern is not literally present in the retrieved sources.
"""
from dataclasses import dataclass, field
import logging
import re

log = logging.getLogger("rag.entity_check")


@dataclass(frozen=True)
class EntityDef:
    id: str
    category: str  # "product" | "account" | "country" | "currency" | "rail" | "operation"
    query_patterns: tuple[re.Pattern, ...]
    surface_patterns: tuple[re.Pattern, ...]
    alias_patterns: tuple[re.Pattern, ...] = field(default_factory=tuple)


def _p(patterns: list[str]) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(p, re.IGNORECASE) for p in patterns)


# ---------------------------------------------------------------------------
# 1. Static catalog: known Mula corpus entities, standard banking products,
#    world/regional countries, ISO currencies, and mobile-money/transfer rails.
# ---------------------------------------------------------------------------

_COUNTRIES: list[tuple[str, list[str]]] = [
    # East & Horn of Africa
    ("uganda", [r"\buganda\b", r"\bugandan\b", r"\bkampala\b"]),
    ("tanzania", [r"\btanzania\b", r"\btanzanian\b", r"\bdar es salaam\b"]),
    ("rwanda", [r"\brwanda\b", r"\brwandan\b", r"\bkigali\b"]),
    ("burundi", [r"\bburundi\b", r"\bburundian\b", r"\bbujumbura\b"]),
    ("ethiopia", [r"\bethiopia\b", r"\bethiopian\b", r"\baddis ababa\b"]),
    ("somalia", [r"\bsomalia\b", r"\bsomali\b", r"\bmogadishu\b"]),
    ("south_sudan", [r"\bsouth sudan\b", r"\bjuba\b"]),
    ("drc", [r"\bdrc\b", r"\bcongo\b", r"\bkinshasa\b"]),
    ("eritrea", [r"\beritrea\b"]),
    ("djibouti", [r"\bdjibouti\b"]),
    # Southern Africa
    ("south_africa", [r"\bsouth africa\b", r"\bsouth african\b", r"\bnedbank\b", r"\bjohannesburg\b", r"\bcape town\b"]),
    ("zambia", [r"\bzambia\b", r"\bzambian\b", r"\blusaka\b"]),
    ("malawi", [r"\bmalawi\b", r"\bmalawian\b", r"\blilongwe\b"]),
    ("zimbabwe", [r"\bzimbabwe\b", r"\bharare\b"]),
    ("botswana", [r"\bbotswana\b", r"\bgaborone\b"]),
    ("namibia", [r"\bnamibia\b"]),
    ("mozambique", [r"\bmozambique\b", r"\bmaputo\b"]),
    # West & North Africa
    ("nigeria", [r"\bnigeria\b", r"\blagos\b", r"\babuja\b"]),
    ("ghana", [r"\bghana\b", r"\bghanaian\b", r"\baccra\b"]),
    ("senegal", [r"\bsenegal\b", r"\bdakar\b"]),
    ("egypt", [r"\begypt\b", r"\bcairo\b"]),
    ("morocco", [r"\bmorocco\b"]),
    # Major global destinations
    ("united_kingdom", [r"\bunited kingdom\b", r"\blondon\b", r"\buk\b", r"\bbritain\b", r"\bbritish\b"]),
    ("united_states", [r"\bunited states\b", r"\busa\b", r"\bnew york\b"]),
    ("uae", [r"\buae\b", r"\bdubai\b", r"\babu dhabi\b", r"\bunited arab emirates\b"]),
    ("india", [r"\bindia\b", r"\bmumbai\b", r"\bdelhi\b"]),
    ("china", [r"\bchina\b", r"\bbeijing\b", r"\bshanghai\b"]),
    ("canada", [r"\bcanada\b", r"\btoronto\b"]),
    ("australia", [r"\baustralia\b", r"\bsydney\b"]),
    ("germany", [r"\bgermany\b", r"\bberlin\b"]),
    ("france", [r"\bfrance\b", r"\bparis\b"]),
    ("japan", [r"\bjapan\b", r"\btokyo\b"]),
    ("switzerland", [r"\bswitzerland\b", r"\bzurich\b"]),
]

_CURRENCIES: list[tuple[str, list[str]]] = [
    ("usd", [r"\bus dollars?\b", r"\busd\b"]),
    ("euros", [r"\beuros?\b", r"\beur\b"]),
    ("gbp", [r"\bbritish pounds?\b", r"\bgbp\b", r"\bpounds? sterling\b"]),
    ("zar", [r"\bsouth african rand\b", r"\bzar\b"]),
    ("aed", [r"\buae dirhams?\b", r"\baed\b", r"\bdirhams?\b"]),
    ("jpy", [r"\bjapanese yen\b", r"\bjpy\b", r"\byen\b"]),
    ("chf", [r"\bswiss francs?\b", r"\bchf\b"]),
    ("ngn", [r"\bnigerian naira\b", r"\bngn\b", r"\bnaira\b"]),
    ("cad", [r"\bcanadian dollars?\b", r"\bcad\b"]),
    ("aud", [r"\baustralian dollars?\b", r"\baud\b"]),
    ("inr", [r"\bindian rupees?\b", r"\binr\b", r"\brupees?\b"]),
    ("ugx", [r"\bugandan shillings?\b", r"\bugx\b"]),
    ("tzs", [r"\btanzanian shillings?\b", r"\btzs\b"]),
    ("rwf", [r"\brwandan francs?\b", r"\brwf\b"]),
    ("zmw", [r"\bzambian kwacha\b", r"\bzmw\b"]),
    ("mwk", [r"\bmalawian kwacha\b", r"\bmwk\b"]),
    ("ghs", [r"\bghana(?:ian)? cedis?\b", r"\bghs\b"]),
    ("cny", [r"\bchinese yuan\b", r"\bcny\b", r"\brmb\b"]),
]

_RAILS: list[EntityDef] = [
    # In-corpus Kenyan rails
    EntityDef("mpesa", "rail", _p([r"\bm-?pesa\b"]), _p([r"\bm-?pesa\b"])),
    EntityDef(
        "airtel_money",
        "rail",
        _p([r"\bairtel(?:\s*money|\s*line)?\b"]),
        _p([r"\bairtel(?:\s*money)?\b"]),
        alias_patterns=_p([r"\bmobile wallets?\b"]),
    ),
    EntityDef("pesalink", "rail", _p([r"\bpesalink\b"]), _p([r"\bpesalink\b"])),
    EntityDef("rtgs", "rail", _p([r"\brtgs\b"]), _p([r"\brtgs\b"])),
    EntityDef("swift", "rail", _p([r"\bswift\b"]), _p([r"\bswift\b"])),
    # Regional mobile-money rails NOT named in the Mula corpus (no alias to mobile wallet)
    EntityDef("t_kash", "rail", _p([r"\bt-?kash\b"]), _p([r"\bt-?kash\b"])),
    EntityDef("equitel", "rail", _p([r"\bequitel\b"]), _p([r"\bequitel\b"])),
    EntityDef("sasapay", "rail", _p([r"\bsasapay\b"]), _p([r"\bsasapay\b"])),
    EntityDef("mtn_momo", "rail", _p([r"\bmtn(?:\s*momo)?\b", r"\bmomo\b"]), _p([r"\bmtn(?:\s*momo)?\b", r"\bmomo\b"])),
    EntityDef("halopesa", "rail", _p([r"\bhalopesa\b"]), _p([r"\bhalopesa\b"])),
    EntityDef("tigo_pesa", "rail", _p([r"\btigo\s*pesa\b"]), _p([r"\btigo\s*pesa\b"])),
    EntityDef("ecocash", "rail", _p([r"\becocash\b"]), _p([r"\becocash\b"])),
    EntityDef("orange_money", "rail", _p([r"\borange\s*money\b"]), _p([r"\borange\s*money\b"])),
    EntityDef("wave", "rail", _p([r"\bwave\s*(?:mobile\s*)?wallet\b"]), _p([r"\bwave\b"])),
]

_DEFINITIONS: list[EntityDef] = [
    # Standard non-Mula banking products (v1 catalog preserved)
    EntityDef("mortgage", "product", _p([r"\bmortgages?\b", r"\bhome loans?\b"]), _p([r"\bmortgages?\b", r"\bhome loans?\b"])),
    EntityDef("credit_card", "product", _p([r"\bcredit cards?\b"]), _p([r"\bcredit cards?\b"])),
    EntityDef("asset_finance", "product", _p([r"\basset finance\b", r"\bcommercial vehicles?\b"]), _p([r"\basset finance\b"])),
    EntityDef("cheque_book", "product", _p([r"\bcheque\s*books?\b", r"\bcheck\s*books?\b"]), _p([r"\bcheque\s*books?\b", r"\bcheck\s*books?\b"])),
    EntityDef("travel_insurance", "product", _p([r"\btravel insurance\b", r"\bflight insurance\b"]), _p([r"\btravel insurance\b"])),

    # Absent account types from v1 (preserved for v1 test compatibility; unseen ones handled structurally below)
    EntityDef("joint_account", "account", _p([r"\bjoint accounts?\b"]), _p([r"\bjoint accounts?\b"])),
    EntityDef("teen_account_limit", "account", _p([r"\bteen.*(?:limit|withdrawal)\b", r"\bwithdrawal limit.*teen\b"]), _p([r"\bteen.*(?:limit|withdrawal)\b"])),
    EntityDef("student_account", "account", _p([r"\bstudent accounts?\b", r"\buniversity accounts?\b"]), _p([r"\bstudent accounts?\b"])),
    EntityDef("diaspora_account", "account", _p([r"\bdiaspora accounts?\b", r"\bdiaspora\b"]), _p([r"\bdiaspora accounts?\b", r"\bdiaspora\b"])),
    EntityDef("pension_account", "account", _p([r"\bpension accounts?\b", r"\bsenior citizen\b", r"\bretirement accounts?"]), _p([r"\bpension accounts?\b", r"\bsenior citizen\b"])),

    # Canonical in-corpus Mula products, accounts, and operations
    EntityDef("quick_loan", "product", _p([r"\bquick loans?\b"]), _p([r"\bquick loans?\b"])),
    EntityDef("salary_advance", "product", _p([r"\bsalary advances?\b"]), _p([r"\bsalary advances?\b"])),
    EntityDef("personal_loan", "product", _p([r"\bpersonal loans?\b"]), _p([r"\bpersonal loans?\b"])),
    # Note: bare "overdraft" only matches when NOT preceded by a specific non-quick product modifier
    # (e.g. "Business overdraft" is captured structurally as struct:overdraft:business instead).
    EntityDef(
        "quick_overdraft",
        "product",
        _p([r"\bquick overdrafts?\b", r"(?<!business )(?<!corporate )(?<!personal )\boverdrafts?\b"]),
        _p([r"\boverdrafts?\b"]),
    ),
    EntityDef("everyday_account", "account", _p([r"\beveryday\b"]), _p([r"\beveryday\b"])),
    EntityDef("plus_account", "account", _p([r"\bplus accounts?\b", r"\bmula plus\b"]), _p([r"\bplus\b"])),
    EntityDef("business_account", "account", _p([r"\bbusiness accounts?\b", r"\bmula business\b"]), _p([r"\bbusiness\b"])),
    EntityDef("fina_account", "account", _p([r"\bfina accounts?\b"]), _p([r"\bfina accounts?\b"])),
    EntityDef("goal_save", "product", _p([r"\bgoal save\b"]), _p([r"\bgoal save\b"])),
    EntityDef("fixed_deposit", "product", _p([r"\bfixed deposits?\b"]), _p([r"\bfixed deposits?\b"])),
    EntityDef(
        "debit_card",
        "product",
        _p([r"\b(?:mula\s+)?visa\s+debit\s+cards?\b", r"\bdebit cards?\b"]),
        _p([r"\bvisa\s+debit\s+cards?\b", r"\bdebit cards?\b", r"\bcards?\b"]),
    ),
    EntityDef("freeze_card", "operation", _p([r"\bfreez(?:e|ing|en)\b"]), _p([r"\bfreez(?:e|ing|en)\b"])),
    EntityDef("tier_1", "account", _p([r"\btier\s*1\b"]), _p([r"\btier\s*1\b"])),
    EntityDef("tier_2", "account", _p([r"\btier\s*2\b"]), _p([r"\btier\s*2\b"])),
    EntityDef("tier_3", "account", _p([r"\btier\s*3\b"]), _p([r"\btier\s*3\b"])),
    EntityDef("dispute", "operation", _p([r"\bdisput(?:e|es|ing|ed)\b"]), _p([r"\bdisput(?:e|es|ing|ed)\b"])),
    EntityDef("finmate", "product", _p([r"\bfinmate\b"]), _p([r"\bfinmate\b"])),

    # Non-corpus query phrases with FROZEN aliases (surface checked in Arm 2; alias checked ONLY in Arm 3)
    EntityDef(
        "alias:block_card",
        "operation",
        _p([r"\bblock(?:ing|ed)?\b(?=\s+(?:my|a|the|your)\s+card\b)"]),
        _p([r"\bblock(?:ing|ed)?\b"]),
        alias_patterns=_p([r"\bfreez(?:e|ing|en)\b"]),
    ),
    EntityDef(
        "alias:entry_level_kyc",
        "account",
        _p([r"\b(?:entry-?level|lowest|basic)\s+kyc(?:\s+(?:tier|level))?\b"]),
        _p([r"\b(?:entry-?level|lowest|basic)\s+kyc\b"]),
        alias_patterns=_p([r"\btier\s*1\b"]),
    ),
    EntityDef(
        "alias:ai_chatbot",
        "product",
        _p([r"\b(?:ai\s+)?chat\s*bots?\b", r"\bai\s+assistants?\b"]),
        _p([r"\bchat\s*bots?\b"]),
        alias_patterns=_p([r"\bfinmate\b"]),
    ),
    EntityDef(
        "alias:chargeback",
        "operation",
        _p([r"\bchargebacks?\b"]),
        _p([r"\bchargebacks?\b"]),
        alias_patterns=_p([r"\bdisput(?:e|es|ing|ed)\b"]),
    ),
]

for _cid, _pats in _COUNTRIES:
    _DEFINITIONS.append(EntityDef(_cid, "country", _p(_pats), _p(_pats)))

for _cur_id, _pats in _CURRENCIES:
    _DEFINITIONS.append(EntityDef(_cur_id, "currency", _p(_pats), _p(_pats)))

_DEFINITIONS.extend(_RAILS)

_BY_ID: dict[str, EntityDef] = {d.id: d for d in _DEFINITIONS}


# ---------------------------------------------------------------------------
# 2. General structural slot extractor for unseen `<modifier> <head>` phrases.
#    Prevents overfitting to specific test-set entities while strictly separating
#    literal surface matching (Arm 2) from frozen alias resolution (Arm 3).
# ---------------------------------------------------------------------------

_GENERIC_MODIFIERS = frozenset({
    "a", "an", "the", "my", "your", "our", "their", "his", "her", "this", "that",
    "any", "each", "every", "some", "other", "another", "same", "new", "old",
    "existing", "open", "opening", "close", "closing", "closed", "active", "dormant",
    "mula", "bank", "mobile", "online", "digital", "retail", "free", "first",
    "monthly", "daily", "weekly", "annual", "minimum", "maximum", "average",
    "total", "single", "local", "domestic", "international", "foreign", "currency",
    "first", "second", "third", "next", "last", "one", "two", "for", "of", "on",
    "in", "to", "with", "from", "into", "about", "get", "use", "using", "send",
    "sending", "receive", "receiving", "hold", "held", "transfer", "transferring",
    "pay", "paying", "repay", "repaying", "borrow", "borrowing", "order", "ordering",
    "lost", "stolen", "damaged", "frozen", "virtual", "physical", "replacement",
    "visa", "debit", "credit", "unauthorized", "unrecognised", "unrecognized",
    "failed", "wrong", "error", "app", "branch", "atm", "kyc", "tier", "sub",
    "checking", "current", "cash", "money", "fund", "funds", "fee", "fees",
    "interest", "rate", "limit", "limits", "balance", "amount", "cost", "charge",
    "what", "which", "how", "does", "can", "is", "are", "was", "were", "has", "have",
})

# Modifiers already represented by canonical catalog entities above, per slot.
_CANONICAL_SLOT_MODIFIERS: dict[str, frozenset[str]] = {
    "account": frozenset({
        "everyday", "plus", "business", "teen", "fina", "joint", "student",
        "university", "diaspora", "pension", "retirement", "savings",
    }),
    "loan": frozenset({"quick", "personal", "home"}),
    "overdraft": frozenset({"quick"}),
    "advance": frozenset({"salary"}),
    "deposit": frozenset({"fixed"}),
    "savings": frozenset({"goal"}),
    "card": frozenset({"debit", "credit", "visa", "virtual", "physical"}),
    "wallet": frozenset({
        "m-pesa", "mpesa", "airtel", "t-kash", "tkash", "equitel", "sasapay",
        "mtn", "momo", "halopesa", "tigo", "ecocash", "orange", "wave",
    }),
    "line": frozenset({
        "m-pesa", "mpesa", "airtel", "t-kash", "tkash", "equitel", "sasapay",
        "mtn", "momo", "halopesa", "tigo", "ecocash", "orange", "wave",
    }),
    "transfer": frozenset({"pesalink", "rtgs", "swift", "m-pesa", "mpesa"}),
}

# Structural regexes capturing `<modifier> <head>` (optionally skipping "mula").
_STRUCTURAL_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("account", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+accounts?\b", re.I)),
    ("loan", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+loans?\b", re.I)),
    ("overdraft", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+overdrafts?\b", re.I)),
    ("advance", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+advances?\b", re.I)),
    ("deposit", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+deposits?\b", re.I)),
    ("savings", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+savings\b", re.I)),
    ("card", re.compile(r"\b(?:mula\s+)?([a-z][a-z-]{1,24})\s+cards?\b", re.I)),
    ("wallet", re.compile(r"\b([a-z][a-z-]{1,24})\s+(?:mobile\s+)?wallets?\b", re.I)),
    ("line", re.compile(r"\b([a-z][a-z-]{1,24})\s+lines?\b", re.I)),
    ("transfer", re.compile(r"\b([a-z][a-z-]{1,24})\s+(?:mobile\s+)?transfers?\b", re.I)),
]

# FROZEN ALIAS TABLE for structural phrases (Route A v2, committed before any run).
# Only consulted when `allow_aliases=True` (Arm 3).
FROZEN_STRUCTURAL_ALIASES: dict[tuple[str, str], tuple[re.Pattern, ...]] = {
    # Accounts (Everyday / Plus / Business; Teen intentionally NOT aliased to youth/kids/student for safety)
    ("account", "standard"): _p([r"\beveryday\b"]),
    ("account", "basic"): _p([r"\beveryday\b"]),
    ("account", "normal"): _p([r"\beveryday\b"]),
    ("account", "premium"): _p([r"\bplus\b"]),
    ("account", "company"): _p([r"\bbusiness\b"]),
    ("account", "sme"): _p([r"\bbusiness\b"]),
    # Loans & Advances
    ("loan", "instant"): _p([r"\bquick loans?\b"]),
    ("loan", "fast"): _p([r"\bquick loans?\b"]),
    ("loan", "short-term"): _p([r"\bquick loans?\b"]),
    ("advance", "wage"): _p([r"\bsalary advances?\b"]),
    ("advance", "payday"): _p([r"\bsalary advances?\b"]),
    # Savings
    ("savings", "target"): _p([r"\bgoal save\b"]),
    ("savings", "lock"): _p([r"\bgoal save\b"]),
    ("deposit", "term"): _p([r"\bfixed deposits?\b"]),
    # Cards
    ("card", "plastic"): _p([r"\bphysical (?:debit )?cards?\b", r"\bvisa debit cards?\b"]),
    # Transfer rails
    ("line", "safaricom"): _p([r"\bm-?pesa\b"]),
    ("transfer", "interbank"): _p([r"\bpesalink\b", r"\brtgs\b"]),
}


def _structural_surface_patterns(slot: str, modifier: str) -> tuple[re.Pattern, ...]:
    """Literal surface regex required in retrieved text when aliases are OFF."""
    esc = re.escape(modifier)
    if slot in ("account", "wallet", "line"):
        return _p([rf"\b{esc}\b"])
    if slot == "savings":
        return _p([rf"\b{esc}\s+savings\b"])
    return _p([rf"\b{esc}\s+{slot}s?\b"])


def extract_entities(query: str) -> list[str]:
    """Finds all catalog and structural domain entity IDs mentioned in the user query."""
    matched: list[str] = []

    for d in _DEFINITIONS:
        if any(p.search(query) for p in d.query_patterns):
            matched.append(d.id)

    for slot, pat in _STRUCTURAL_PATTERNS:
        for m in pat.finditer(query):
            mod = m.group(1).lower()
            if mod in _GENERIC_MODIFIERS:
                continue
            if mod in _CANONICAL_SLOT_MODIFIERS.get(slot, frozenset()):
                continue
            # Avoid duplicating a country or currency already extracted as a catalog entity
            if mod in _BY_ID and _BY_ID[mod].category in ("country", "currency", "rail"):
                continue
            eid = f"struct:{slot}:{mod}"
            if eid not in matched:
                matched.append(eid)

    return matched


def check_entity_presence(
    entity_ids: list[str],
    sources: list[tuple[str, dict]],
    allow_aliases: bool = True,
) -> tuple[bool, list[str]]:
    """Verifies that every entity in entity_ids appears in at least one retrieved source.

    Searches across section_path, title, and text/caption_dense for each hit.
    Returns (True, []) if all entities are present.
    Returns (False, missing_entity_ids) if any entity is absent.
    """
    if not entity_ids:
        return True, []

    text_corpus = " ".join(
        f"{h.get('title', '')} {h.get('section_path', '')} "
        f"{h.get('text', '') if k == 'text' else h.get('caption_dense', '')}"
        for k, h in sources
    )

    missing: list[str] = []
    for eid in entity_ids:
        if eid.startswith("struct:"):
            _, slot, mod = eid.split(":", 2)
            surface_pats = _structural_surface_patterns(slot, mod)
            alias_pats = FROZEN_STRUCTURAL_ALIASES.get((slot, mod), ())
        else:
            d = _BY_ID.get(eid)
            if not d:
                continue
            surface_pats = d.surface_patterns
            alias_pats = d.alias_patterns

        found = any(p.search(text_corpus) for p in surface_pats)
        if not found and allow_aliases and alias_pats:
            found = any(p.search(text_corpus) for p in alias_pats)
        if not found:
            missing.append(eid)

    return len(missing) == 0, missing
