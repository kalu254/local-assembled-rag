"""Settings, read from the environment once at startup. A missing required value stops the
process. Everything that changes an answer is here, and is reported by /health."""
import os
from dataclasses import dataclass

REQUIRED = ("ASSIST_API_TOKEN", "ASSIST_DOOR_URL", "ASSIST_TOKEN_URL", "ASSIST_CLIENT_ID", "ASSIST_CLIENT_SECRET")
MEMORIES = ("A", "B")


@dataclass(frozen=True)
class Settings:
    api_token: str
    door_url: str
    token_url: str
    client_id: str
    client_secret: str
    scope: str = "tools.public"
    # B rebuilds from the customer's messages each turn and is the target (plan.md); A also shows
    # the model the assistant's earlier answers. Both are measured at M2a.
    memory: str = "B"
    max_model_calls: int = 4
    max_tool_calls: int = 4
    turn_seconds: float = 60.0
    max_messages: int = 12
    default_country: str = "KE"
    ollama_url: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:7b-instruct-q8_0"
    temperature: float = 0.0
    seed: int = 7
    num_ctx: int = 4096
    keep_alive: str = "30m"

    def __post_init__(self) -> None:
        if self.memory not in MEMORIES:
            raise RuntimeError(f"ASSIST_MEMORY must be one of {MEMORIES}")
        if self.max_model_calls < 1 or self.max_tool_calls < 1 or self.turn_seconds <= 0:
            raise RuntimeError("the turn's bounds must be positive")

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        env = dict(os.environ if env is None else env)
        missing = [name for name in REQUIRED if not env.get(name, "").strip()]
        if missing:
            raise RuntimeError(f"Refusing to start: not set: {', '.join(missing)}")

        def text(name: str, default: str) -> str:
            return env.get(name, "").strip() or default

        return cls(
            api_token=env["ASSIST_API_TOKEN"].strip(),
            door_url=env["ASSIST_DOOR_URL"].strip(),
            token_url=env["ASSIST_TOKEN_URL"].strip(),
            client_id=env["ASSIST_CLIENT_ID"].strip(),
            client_secret=env["ASSIST_CLIENT_SECRET"],
            scope=text("ASSIST_SCOPE", cls.scope),
            memory=text("ASSIST_MEMORY", cls.memory),
            max_model_calls=int(text("ASSIST_MAX_MODEL_CALLS", str(cls.max_model_calls))),
            max_tool_calls=int(text("ASSIST_MAX_TOOL_CALLS", str(cls.max_tool_calls))),
            turn_seconds=float(text("ASSIST_TURN_SECONDS", str(cls.turn_seconds))),
            max_messages=int(text("ASSIST_MAX_MESSAGES", str(cls.max_messages))),
            default_country=text("ASSIST_DEFAULT_COUNTRY", cls.default_country),
            ollama_url=text("ASSIST_OLLAMA_URL", cls.ollama_url).rstrip("/"),
            model=text("ASSIST_MODEL", cls.model),
            temperature=float(text("ASSIST_TEMPERATURE", str(cls.temperature))),
            seed=int(text("ASSIST_SEED", str(cls.seed))),
            num_ctx=int(text("ASSIST_NUM_CTX", str(cls.num_ctx))),
            keep_alive=text("ASSIST_KEEP_ALIVE", cls.keep_alive),
        )

    def public(self) -> dict[str, object]:
        """What /health may show. Never a secret."""
        return {
            "door_url": self.door_url, "scope": self.scope, "memory": self.memory,
            "max_model_calls": self.max_model_calls, "max_tool_calls": self.max_tool_calls,
            "turn_seconds": self.turn_seconds, "max_messages": self.max_messages,
            "default_country": self.default_country, "model": self.model,
            "temperature": self.temperature, "seed": self.seed, "num_ctx": self.num_ctx,
            "keep_alive": self.keep_alive,
        }
