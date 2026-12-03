"""The process: `uvicorn assistant.main:app`. Reads its settings once and refuses to start
without them."""
import contextlib

import httpx2

from assistant import log
from assistant.api import build_app
from assistant.door import HostToken, McpDoor
from assistant.model import OllamaModel
from assistant.settings import Settings

log.configure()
_settings = Settings.from_env()

# All on this machine. trust_env=False: no proxy from the environment may carry a request away.
_auth_http = httpx2.AsyncClient(timeout=httpx2.Timeout(5.0, connect=2.0), trust_env=False)
_model_http = httpx2.AsyncClient(timeout=httpx2.Timeout(_settings.turn_seconds, connect=2.0), trust_env=False)


def _door_http(headers: dict[str, str]) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(10.0, connect=2.0), trust_env=False)


@contextlib.asynccontextmanager
async def _lifespan(app):
    try:
        yield
    finally:
        await _auth_http.aclose()
        await _model_http.aclose()


app = build_app(
    _settings,
    model=OllamaModel(http=_model_http, url=_settings.ollama_url, model=_settings.model,
                      temperature=_settings.temperature, seed=_settings.seed, num_ctx=_settings.num_ctx,
                      keep_alive=_settings.keep_alive),
    door=McpDoor(url=_settings.door_url,
                 token=HostToken(token_url=_settings.token_url, client_id=_settings.client_id,
                                 client_secret=_settings.client_secret, scope=_settings.scope, http=_auth_http),
                 http_factory=_door_http),
    lifespan=_lifespan,
)
