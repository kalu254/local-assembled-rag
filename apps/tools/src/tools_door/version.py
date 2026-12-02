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
    """The commit, and whether apps/tools differed from it. TOOLS_COMMIT wins where there is no
    checkout; nothing can be said about a working tree there, so dirty is None."""
    given = os.getenv("TOOLS_COMMIT", "").strip()
    if given:
        return given[:12], None
    head = _git("rev-parse", "HEAD")
    if not head or not head.strip():
        return "unknown", None
    changed = _git("status", "--porcelain", "--", str(_HERE.parents[1]))
    return head.strip()[:12], None if changed is None else bool(changed.strip())
