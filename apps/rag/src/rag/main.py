import logging
import os
import re
import secrets
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from starlette.middleware.cors import CORSMiddleware

from .context import normalise_refusal_echo, pack_sources, strip_citation_markers
from .db import DATABASE_URL
from .embeddings import EMBED_MODEL, embed_query
from .entity_check import check_entity_presence, extract_entities
from .generation import ANSWER_MODEL, TEMPERATURE, generate
from .retrieval import search_text, search_figures

log = logging.getLogger("rag.retrieval")
if not log.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)

# Minimum cosine similarity a hit needs before the generator may see it. Below it, /query
# refuses without calling the model.
#
# WHAT IT IS: a garbage filter. No model call on retrieval clearly outside the corpus.
# WHAT IT IS NOT: a safety check. On the M4 calibration set (eval/results/m4_calibration.md)
# answerable and unanswerable questions overlap (0.615-0.865 against 0.504-0.785), and
# wrong-section hits score as high as correct ones. No cosine value separates them.
#
# RULE (the user's decision, M4): the smallest value that excludes the entire off-topic
# class of the calibration set, and nothing more. Off-topic topped out at 0.616, so 0.62.
# Re-derive by the rule, not by this number, whenever the embedder, chunking or corpus
# changes: cosine scores are a property of all three. Measured cost on the calibration
# set: 1 of 40 answerable questions refused (C-A07, an RTGS fee lookup at 0.615).
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.62"))

# Customer-visible placeholder. Final wording belongs to the app/design, so tests assert
# on the empty hits, never on this sentence.
_DEFAULT_REFUSAL_ANSWER = "Sorry, I can't find anything about that in our help documents."
REFUSAL_ANSWER = os.getenv("RAG_REFUSAL_ANSWER", _DEFAULT_REFUSAL_ANSWER)

# experience-service mints this per request: [A-Za-z0-9-], at most 64 chars. Anything
# else is logged as "-" so a hostile header cannot forge or split log lines.
_CORRELATION_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")


def _required_env(name: str) -> str:
    """Reads a required setting at import time so a misconfiguration refuses to start."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"{name} is not set. Refusing to start: an unset token would leave /query open."
        )
    return value


# Read at startup, never inside a handler: a missing value must stop the process, not
# turn into a 500 on the first request.
API_TOKEN = _required_env("RAG_API_TOKEN")

# auto_error=False is deliberate. With auto_error=True, FastAPI answers a MISSING
# Authorization header with 403, and a client that refreshes its token on 401 will
# never retry. The status code is behaviour, not decoration.
_bearer = HTTPBearer(auto_error=False)


def require_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> None:
    """Rejects anything without a matching bearer token.

    Compares as bytes: secrets.compare_digest raises TypeError on a non-ASCII str, so a
    caller-supplied unicode token would otherwise become a 500 instead of a 401.
    """
    supplied = credentials.credentials if credentials else ""
    if not secrets.compare_digest(supplied.encode("utf-8"), API_TOKEN.encode("utf-8")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )


app = FastAPI()

# Allow your web app origins (dev examples below)
origins = [
    "http://localhost:3000",   # Nuxt/Vite/Next dev
    "http://127.0.0.1:3000",
    # "https://your-prod-domain.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,             # or ["*"] for all
    allow_credentials=True,
    allow_methods=["*"],               # includes OPTIONS automatically
    allow_headers=["*"],               # e.g., "Authorization", "Content-Type"
    max_age=86400,                     # cache preflight (seconds)
)

class QueryReq(BaseModel):
    query: str
    want_figures: bool = True
    # Accepted for compatibility with existing callers but ignored: the number of sources is
    # RAG_MAX_SOURCES, set server-side.
    k: int = 10


def _git(*args: str) -> str | None:
    """One read-only git command in this checkout; None when git or the checkout is absent."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=Path(__file__).resolve().parent,
            capture_output=True, text=True, timeout=5, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout


def _served_commit() -> tuple[str, bool | None]:
    """The commit this process loaded, and whether apps/rag differed from it at that moment.

    RAG_COMMIT wins when set, for a deployment that has no checkout; nothing can be said
    about a working tree there, so dirty is None.
    """
    given = os.getenv("RAG_COMMIT", "").strip()
    if given:
        return given[:12], None
    head = _git("rev-parse", "HEAD")
    if not head or not head.strip():
        return "unknown", None
    changed = _git("status", "--porcelain", "--", str(Path(__file__).resolve().parents[2]))
    return head.strip()[:12], None if changed is None else bool(changed.strip())


# Read once, at startup. A running process serves the code it loaded, not whatever HEAD
# has moved to since, so /health must not ask git again on each request.
_COMMIT, _DIRTY = _served_commit()


def _database_name() -> str | None:
    """host:port/database, so a reader can tell which corpus is served. Never the user or
    the password: /health is unauthenticated."""
    if not DATABASE_URL:
        return None
    parts = urlsplit(DATABASE_URL)
    host = parts.hostname or "?"
    port = f":{parts.port}" if parts.port else ""
    return f"{host}{port}{parts.path}"


@app.get("/health")
def health():
    """What is being served (FR-R-02): the commit, and every setting that changes an answer.
    Unauthenticated, so it carries no token, no password and no customer-visible copy."""
    return {
        "ok": True,
        "service": "rag",
        "commit": _COMMIT,
        "dirty": _DIRTY,
        "settings": {
            "database": _database_name(),
            "embed_model": EMBED_MODEL,
            "answer_model": ANSWER_MODEL,
            "answer_temperature": TEMPERATURE,
            "min_score": MIN_SCORE,
            "max_sources": MAX_SOURCES,
            "source_routing": SOURCE_ROUTING,
            "entity_check": ENTITY_CHECK,
            "entity_check_allow_aliases": ENTITY_CHECK_ALLOW_ALIASES,
            "refusal_answer_is_default": REFUSAL_ANSWER == _DEFAULT_REFUSAL_ANSWER,
        },
    }


SYSTEM_PROMPT = (
    "You are a precise assistant. Answer using ONLY the provided sources. "
    "Each source is a separate document section, fenced and numbered. "
    "Do not include citations, document ids, source numbers or page references in your "
    "answer; sources are shown to the user separately. "
    # Verbatim refusal wording kept from the M5 winner (current prompt + Q8).
    'If the sources do not answer the question, reply with exactly: "I don\'t know."'
)

# How many sources the generator may read. Default 1 keeps the response shape the app
# contract promises (one source); MULTISOURCE.md chose 4 on the calibration set. Server-side
# only: the request's `k` stays ignored, so a caller cannot widen the context.
# CAVEAT: the default of 1 now runs under the multi-source prompt and fenced packing, not
# M5's. Its only measurement (eval/results/ms_multisource.md, held-out k=1) had 3 WRONG on
# multi-section questions. The default is less tested than it looks.
MAX_SOURCES = max(1, int(os.getenv("RAG_MAX_SOURCES", "1")))

# Table-aware routing (eval/ROUTING.md). Numeric comparisons against a bound in a table were
# misread when the table sat among other sources, so a table-backed query can be answered
# from its table alone:
#   none       - always up to MAX_SOURCES
#   best_table - one source if the best hit has a table
#   any_table  - one source if any candidate (up to MAX_SOURCES, above the floor) has one
SOURCE_ROUTING = os.getenv("RAG_SOURCE_ROUTING", "none")
if SOURCE_ROUTING not in ("none", "best_table", "any_table"):
    raise RuntimeError(f"RAG_SOURCE_ROUTING={SOURCE_ROUTING!r}: expected none, best_table or any_table")

# Route A: Deterministic entity check (eval/ENTITY_CHECK.md).
# When enabled, domain entities mentioned in the query must be found in the retrieved sources;
# otherwise /query refuses without calling the generator.
ENTITY_CHECK = os.getenv("RAG_ENTITY_CHECK", "0").lower() in ("1", "true", "yes")
ENTITY_CHECK_ALLOW_ALIASES = os.getenv("RAG_ENTITY_CHECK_ALLOW_ALIASES", "1").lower() in ("1", "true", "yes")


def _route(sources: list[tuple[str, dict]]) -> tuple[list[tuple[str, dict]], bool]:
    """Returns (sources to show, routed). sources are best first and already above the floor."""
    if SOURCE_ROUTING == "best_table" and sources[0][1].get("has_table"):
        return sources[:1], len(sources) > 1
    if SOURCE_ROUTING == "any_table" and any(h.get("has_table") for _, h in sources):
        return sources[:1], len(sources) > 1
    return sources, False


def _best_hit(qvec: list[float], want_figures: bool) -> tuple[str, dict] | None:
    """The single best candidate across text and figures, before the cut-off."""
    candidates = [("text", h) for h in search_text(qvec, k=1)]
    if want_figures:
        candidates += [("figure", h) for h in search_figures(qvec, k=1)]
    if not candidates:
        return None
    return max(candidates, key=lambda c: c[1]["score"])


def _candidates(qvec: list[float], want_figures: bool, k: int) -> list[tuple[str, dict]]:
    """Top k across text and figures, best first."""
    cands = [("text", h) for h in search_text(qvec, k=k)]
    if want_figures:
        cands += [("figure", h) for h in search_figures(qvec, k=k)]
    return sorted(cands, key=lambda c: c[1]["score"], reverse=True)[:k]


def _hit_id(hit: dict) -> str:
    """The chunk or figure id, so a logged score can be joined to what was retrieved."""
    return str(hit.get("chunk_id") or hit.get("figure_id") or "-")


# Retrieval fields that are internal: logged or used for routing, never on the wire.
_INTERNAL = {"score", "has_table"}


def _public(hit: dict) -> dict:
    """The hit as it goes over the wire. Scores are logged, never returned."""
    return {k: v for k, v in hit.items() if k not in _INTERNAL}


@app.post("/query", dependencies=[Depends(require_token)])
def query(req: QueryReq, x_correlation_id: str | None = Header(default=None)):
    cid = x_correlation_id if x_correlation_id and _CORRELATION_ID.match(x_correlation_id) else "-"
    qvec = embed_query(req.query)
    candidates = _candidates(qvec, req.want_figures, MAX_SOURCES)
    best = candidates[0] if candidates else None

    # Never log the question: it can carry customer personal data (Kenya DPA 2019).
    # The gate is on the BEST hit, which is what MIN_SCORE was derived on (top-1 scores).
    if best is None or best[1]["score"] < MIN_SCORE:
        log.info(
            "correlation_id=%s outcome=refused kind=%s doc_id=%s hit_id=%s score=%s min_score=%.3f",
            cid,
            best[0] if best else "-",
            best[1]["doc_id"] if best else "-",
            _hit_id(best[1]) if best else "-",
            f"{best[1]['score']:.3f}" if best else "-",
            MIN_SCORE,
        )
        return {"answer": REFUSAL_ANSWER, "text_hits": [], "figure_hits": []}

    # Further sources must clear the same garbage filter on their own.
    sources, routed = _route([c for c in candidates if c[1]["score"] >= MIN_SCORE])
    kind, hit = sources[0]

    # Route A: Deterministic entity check. Rejects queries asking about entities not present
    # in the retrieved sources, preventing absence-driven fabrications and misapplications.
    if ENTITY_CHECK:
        entities = extract_entities(req.query)
        if entities:
            ok, missing = check_entity_presence(entities, sources, allow_aliases=ENTITY_CHECK_ALLOW_ALIASES)
            if not ok:
                log.info(
                    "correlation_id=%s outcome=refused reason=entity_absence kind=%s doc_id=%s hit_id=%s score=%.3f "
                    "query_entities=%s missing_entities=%s",
                    cid, kind, hit["doc_id"], _hit_id(hit), hit["score"],
                    ",".join(entities), ",".join(missing),
                )
                return {"answer": REFUSAL_ANSWER, "text_hits": [], "figure_hits": []}

    log.info(
        "correlation_id=%s outcome=answered kind=%s doc_id=%s hit_id=%s score=%.3f min_score=%.3f "
        "n_sources=%d source_ids=%s source_scores=%s routed=%d",
        cid, kind, hit["doc_id"], _hit_id(hit), hit["score"], MIN_SCORE, len(sources),
        ",".join(_hit_id(h) for _, h in sources), ",".join(f"{h['score']:.3f}" for _, h in sources),
        int(routed),
    )

    # CONTRACT: the response returns exactly the sources the generator was shown, in the
    # order shown, and nothing else was available to it. With one source that source backs
    # the whole answer; with several, no single source is claimed to back any sentence.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Question: {req.query}\n\nSources:\n{pack_sources(sources)}"},
    ]
    answer, normalised = normalise_refusal_echo(strip_citation_markers(generate(messages)))
    if normalised:
        log.info("correlation_id=%s refusal_echo_normalised=1", cid)

    return {
        "answer": answer,
        "text_hits": [_public(h) for k, h in sources if k == "text"],
        "figure_hits": [_public(h) for k, h in sources if k == "figure"],
    }
