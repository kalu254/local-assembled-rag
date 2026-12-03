"""Profiles and skills: versioned files, loaded once (FR-R-18, FR-R-24).

A profile is one short file a channel: who the customer is to this channel, and the standing
orders the model is given. A skill is a folder: its instructions, the tools it may use, its
sentences, and its settings. Neither holds a figure.

Every sentence of instruction the model is shown is in one of these files, under the version
and the digest `/health` reports, and no module of code holds one. The profile's body is the
system prompt. Its `earlier` and `latest` lines are the two sentences that set the customer's
new message apart from what came before it; `memory.py` arranges the conversation with them.
"""
import hashlib
import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent


class UnknownProfile(Exception):
    pass


class BadProfile(Exception):
    """A profile file that lacks something the host cannot run without. It names the field."""


def _front_matter(text: str) -> tuple[dict[str, str], str]:
    """`key: value` lines between two `---` lines, then the body."""
    if not text.startswith("---\n"):
        return {}, text
    head, _, body = text[4:].partition("\n---\n")
    fields = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        if key.strip():
            fields[key.strip()] = value.strip()
    return fields, body.strip()


@dataclass(frozen=True)
class Skill:
    name: str
    version: str
    instructions: str
    tools: tuple[str, ...]
    sentences: dict[str, Any]
    currency: str
    minor_units: int
    stop_words: frozenset[str]
    price_words: tuple[str, ...]


@dataclass(frozen=True)
class Profile:
    name: str
    version: str
    audience: str
    channel: str
    instructions: str
    earlier: str              # said before the earlier messages, when there are any
    latest: str               # said before the customer's new message
    skills: tuple[Skill, ...]
    digest: str

    @property
    def skill(self) -> Skill:
        return self.skills[0]

    def system_prompt(self) -> str:
        return "\n\n".join([self.instructions, *(skill.instructions for skill in self.skills)])


@cache
def load_skill(name: str) -> Skill:
    folder = _HERE / "skills" / name
    fields, body = _front_matter((folder / "SKILL.md").read_text())
    config = json.loads((folder / "skill.json").read_text())
    return Skill(
        name=fields.get("name", name), version=fields.get("version", "0"), instructions=body,
        tools=tuple(config["tools"]), sentences=json.loads((folder / "sentences.json").read_text()),
        currency=config["currency"], minor_units=int(config["minor_units"]),
        stop_words=frozenset(config["stop_words"]), price_words=tuple(config["price_words"]),
    )


@cache
def load_profile(name: str) -> Profile:
    path = _HERE / "profiles" / f"{name}.md"
    if not name.replace("-", "").isalnum() or not path.is_file():
        raise UnknownProfile(name)
    text = path.read_text()
    fields, body = _front_matter(text)
    skills = tuple(load_skill(skill.strip()) for skill in fields.get("skills", "").split(",") if skill.strip())
    hashed = hashlib.sha256()
    hashed.update(text.encode())
    for skill in skills:
        for part in ("SKILL.md", "skill.json", "sentences.json"):
            hashed.update((_HERE / "skills" / skill.name / part).read_bytes())
    for field in ("earlier", "latest"):
        if not fields.get(field):
            raise BadProfile(f"the profile {name} has no `{field}` line")
    return Profile(name=name, version=fields.get("version", "0"), audience=fields.get("audience", "customer"),
                   channel=fields.get("channel", name), instructions=body, earlier=fields["earlier"],
                   latest=fields["latest"], skills=skills, digest=hashed.hexdigest()[:12])
