"""The process: `uvicorn tools_door.main:app`. Reads its settings once and refuses to start
without them."""
import httpx2

from tools_door import log
from tools_door.server import build_app
from tools_door.settings import Settings

log.configure()
_settings = Settings.from_env()

# Both on this machine or the bank's network. trust_env=False: no proxy from the environment
# may carry a request somewhere else.
_auth_http = httpx2.AsyncClient(timeout=httpx2.Timeout(5.0, connect=2.0), trust_env=False)
_facts_http = httpx2.AsyncClient(timeout=httpx2.Timeout(5.0, connect=2.0), trust_env=False)


async def _close() -> None:
    await _auth_http.aclose()
    await _facts_http.aclose()


app = build_app(_settings, auth_http=_auth_http, facts_http=_facts_http, on_shutdown=_close)
