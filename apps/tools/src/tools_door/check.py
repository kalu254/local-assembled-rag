"""`make check-tools` (R-031): health, no token, wrong audience, right token.

Talks to the running door and to auth-service's token endpoint, both on this machine. It calls
no tool, so it sends no question. A step that cannot run says "not run" and why; it is never
reported as passed.
"""
import os
import sys

import httpx2

DOOR = os.getenv("TOOLS_URL", "http://127.0.0.1:8002")
MODERN = {"accept": "application/json, text/event-stream", "content-type": "application/json",
          "mcp-protocol-version": "2026-07-28", "mcp-method": "tools/list"}
LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}}}


def _token(http: httpx2.Client, client_id: str | None, secret: str | None, scope: str) -> tuple[str | None, str]:
    url = os.getenv("TOOLS_TOKEN_URL")
    if not (url and client_id and secret):
        return None, "its client id, secret or TOOLS_TOKEN_URL is not set"
    try:
        response = http.post(url, data={"grant_type": "client_credentials", "client_id": client_id,
                                        "client_secret": secret, "scope": scope})
    except httpx2.HTTPError as exc:
        return None, f"the token endpoint did not answer ({type(exc).__name__})"
    if response.status_code != 200:
        return None, f"the token endpoint answered {response.status_code}"
    return response.json().get("access_token"), ""


def _list(http: httpx2.Client, token: str | None) -> int:
    headers = dict(MODERN, **({"authorization": f"Bearer {token}"} if token else {}))
    return http.post(f"{DOOR}/mcp", json=LIST, headers=headers).status_code


def main() -> int:
    failed = not_run = 0
    with httpx2.Client(timeout=5.0, trust_env=False) as http:
        def report(name: str, got: object, want: int) -> None:
            nonlocal failed
            ok = got == want
            failed += not ok
            print(f"{name:<15}{got!s:<6}(want {want}){'' if ok else '   FAILED'}")

        try:
            report("health", http.get(f"{DOOR}/health").status_code, 200)
            report("no token", _list(http, None), 401)
        except httpx2.HTTPError as exc:
            print(f"the door did not answer at {DOOR} ({type(exc).__name__}); nothing was checked")
            return 2

        # The door's own token is for the facts service, so the door must refuse it.
        own, why = _token(http, os.getenv("TOOLS_CLIENT_ID"), os.getenv("TOOLS_CLIENT_SECRET"),
                          os.getenv("TOOLS_FACTS_SCOPE", "facts.read"))
        if own is None:
            not_run += 1
            print(f"wrong audience not run: {why}")
        else:
            report("wrong audience", _list(http, own), 401)

        caller, why = _token(http, os.getenv("TOOLS_CHECK_CLIENT_ID"), os.getenv("TOOLS_CHECK_CLIENT_SECRET"),
                             "tools.public")
        if caller is None:
            not_run += 1
            print(f"right token    not run: {why}")
        else:
            report("right token", _list(http, caller), 200)
    if not_run:
        print(f"{not_run} step(s) not run")
    return 1 if failed else (3 if not_run else 0)


if __name__ == "__main__":
    sys.exit(main())
