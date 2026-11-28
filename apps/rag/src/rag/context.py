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


def pack_snippet(hit: dict, kind: str, max_chars: int = 6000) -> str:
    """Formats the single hit the generator is allowed to read.

    Deliberately carries no doc id, so the model has no marker to copy into its answer.
    """
    body = hit["text"] if kind == "text" else hit["caption_dense"]
    label = "TEXT" if kind == "text" else "FIGURE"
    return f"{label} (page {hit['page']})\n{body}"[:max_chars]
