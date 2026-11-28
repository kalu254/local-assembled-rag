import re

# Matches inline citation markers such as "[doc:4c623de9-... p:2]" or "[doc:ID]".
# Sources are returned as structured hits; markers in the prose are noise on screen and are
# read aloud character by character by the app's text-to-speech.
_CITATION_MARKER = re.compile(r"\s*\[doc:[^\]]*\]")


def strip_citation_markers(text: str) -> str:
    return _CITATION_MARKER.sub("", text).strip()


def pack_snippet(hit: dict, kind: str, max_chars: int = 6000) -> str:
    """Formats the single hit the generator is allowed to read.

    Deliberately carries no doc id, so the model has no marker to copy into its answer.
    """
    body = hit["text"] if kind == "text" else hit["caption_dense"]
    label = "TEXT" if kind == "text" else "FIGURE"
    return f"{label} (page {hit['page']})\n{body}"[:max_chars]
