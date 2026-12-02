"""Settings, read from the environment once at startup.

A missing required value stops the process: an unset issuer or audience would otherwise leave
the door accepting tokens it cannot check.
"""
import os
from dataclasses import dataclass

REQUIRED = (
    "TOOLS_ISSUER",
    "TOOLS_JWKS_URL",
    "TOOLS_AUDIENCE",
    "TOOLS_FACTS_URL",
    "TOOLS_TOKEN_URL",
    "TOOLS_CLIENT_ID",
    "TOOLS_CLIENT_SECRET",
)


@dataclass(frozen=True)
class Settings:
    issuer: str
    jwks_url: str
    audience: str
    facts_url: str
    token_url: str
    client_id: str
    client_secret: str
    facts_scope: str = "facts.read"
    default_country: str = "KE"
    allowed_hosts: tuple[str, ...] = ("127.0.0.1:*", "localhost:*")
    allowed_origins: tuple[str, ...] = ("http://127.0.0.1:*", "http://localhost:*")

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        env = dict(os.environ if env is None else env)
        missing = [name for name in REQUIRED if not env.get(name, "").strip()]
        if missing:
            raise RuntimeError(f"Refusing to start: not set: {', '.join(missing)}")

        def many(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
            raw = env.get(name, "").strip()
            return tuple(part.strip() for part in raw.split(",") if part.strip()) if raw else default

        return cls(
            issuer=env["TOOLS_ISSUER"].strip(),
            jwks_url=env["TOOLS_JWKS_URL"].strip(),
            audience=env["TOOLS_AUDIENCE"].strip(),
            facts_url=env["TOOLS_FACTS_URL"].strip().rstrip("/"),
            token_url=env["TOOLS_TOKEN_URL"].strip(),
            client_id=env["TOOLS_CLIENT_ID"].strip(),
            client_secret=env["TOOLS_CLIENT_SECRET"],
            facts_scope=env.get("TOOLS_FACTS_SCOPE", "").strip() or cls.facts_scope,
            default_country=env.get("TOOLS_DEFAULT_COUNTRY", "").strip() or cls.default_country,
            allowed_hosts=many("TOOLS_ALLOWED_HOSTS", cls.allowed_hosts),
            allowed_origins=many("TOOLS_ALLOWED_ORIGINS", cls.allowed_origins),
        )

    def public(self) -> dict[str, object]:
        """What /health may show. Never the secret."""
        return {
            "protocol_revision": "2026-07-28",
            "issuer": self.issuer,
            "audience": self.audience,
            "facts_url": self.facts_url,
            "facts_scope": self.facts_scope,
            "default_country": self.default_country,
        }
