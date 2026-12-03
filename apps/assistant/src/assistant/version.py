"""Which commit this process loaded (FR-R-02). Read once, at startup."""
import os
import subprocess
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _git(*args: str) -> str | None:
    try:
        done = subprocess.run(["git", *args], cwd=_HERE, capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout


def served_commit() -> tuple[str, bool | None]:
    given = os.getenv("ASSIST_COMMIT", "").strip()
    if given:
        return given[:12], None
    head = _git("rev-parse", "HEAD")
    if not head or not head.strip():
        return "unknown", None
    # A record a live command wrote is not a change to what is served: left in, the second
    # command of a row would call a clean commit dirty because of the first one's record.
    app = _HERE.parents[1]
    changed = _git("status", "--porcelain", "--", str(app), f":(exclude){app / 'eval' / 'results'}")
    return head.strip()[:12], None if changed is None else bool(changed.strip())
