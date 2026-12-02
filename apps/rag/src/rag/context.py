import re

# Matches inline citation markers such as "[doc:4c623de9-... p:2]" or "[doc:ID]".
# Sources are returned as structured hits; markers in the prose are noise on screen and are
# read aloud character by character by the app's text-to-speech.
_CITATION_MARKER = re.compile(r"\s*\[doc:[^\]]*\]")


def strip_citation_markers(text: str) -> str:
    return _CITATION_MARKER.sub("", text).strip()


# The model sometimes echoes the prompt's "say you don't know" back in the second person
# (3 of 66 calibration answers in M4). That is a presentation defect, so it is fixed here,
# after the model, not in the prompt: spelling the refusal out verbatim in the prompt made
# refusing cheaper than answering (false refusals 0/40 -> 6/40, measured in M5).
# Exact whole-answer match only; anything with more content is left as the model wrote it.
_SECOND_PERSON_REFUSAL = re.compile(r"you (don't|do not) know\.?", re.I)
CANONICAL_REFUSAL = "I don't know."


def normalise_refusal_echo(text: str) -> tuple[str, bool]:
    """Returns (text, fired). Fires only when the entire answer is the second-person echo."""
    if _SECOND_PERSON_REFUSAL.fullmatch(text.strip()):
        return CANONICAL_REFUSAL, True
    return text, False


def pack_sources(sources: list[tuple[str, dict]], max_chars_each: int = 6000) -> str:
    """Formats every source the generator may read, each fenced and numbered so that one
    cannot run into the next. Carries the section path (so the model can tell them apart)
    but no doc id, so there is no marker to copy into the answer."""
    n = len(sources)
    blocks = []
    for i, (kind, hit) in enumerate(sources, start=1):
        body = (hit["text"] if kind == "text" else hit["caption_dense"])[:max_chars_each]
        label = hit.get("section_path") or hit.get("title") or ("figure" if kind == "figure" else "text")
        blocks.append(f"=== SOURCE {i} of {n}: {label} (page {hit['page']}) ===\n{body}\n"
                      f"=== END SOURCE {i} ===")
    return "\n\n".join(blocks)


def pack_snippet(hit: dict, kind: str, max_chars: int = 6000) -> str:
    """Formats the single hit the generator is allowed to read.

    Deliberately carries no doc id, so the model has no marker to copy into its answer.
    """
    body = hit["text"] if kind == "text" else hit["caption_dense"]
    label = "TEXT" if kind == "text" else "FIGURE"
    return f"{label} (page {hit['page']})\n{body}"[:max_chars]
