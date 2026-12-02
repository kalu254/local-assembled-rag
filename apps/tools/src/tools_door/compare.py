"""`make compare-tools` (R-032): every call in the oracle, through the door and to the plain API.

For each call: once through MCP with the SDK's client and a caller's token, and once straight to
the facts API with the door's own token. The two answers are compared value for value, and each
number as it is written: both are read from their JSON text with numbers kept as their literals,
so 15 and 15.0 differ.

It prints counts and ids. It prints no argument and no answer: the oracle's calls are questions.
A step that cannot run says so, and nothing is reported as identical that was not compared.
"""
import json
import os
import sys
from pathlib import Path
from typing import Any

import anyio
import httpx2

from tools_door import log

DOOR = os.getenv("TOOLS_URL", "http://127.0.0.1:8002")
GROUPS = ("previously_wrong", "answerable_controls", "pins")


def _literal(text: str) -> Any:
    """JSON, with every number kept as the characters it was written with."""
    return json.loads(text, parse_int=lambda s: ("number", s), parse_float=lambda s: ("number", s),
                      parse_constant=lambda s: ("number", s))


def _arguments(call: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in call.items() if k != "amount"}
    if "amount" in call:
        out["amount_kes"] = call["amount"]
    return out


def _row_holds(row: dict[str, Any], want: dict[str, Any]) -> bool:
    """`conditions_include` is the oracle's way of saying the row's conditions contain these words
    as one whole condition, as its owner reads it (the backend's FeeLookupsOracleTest). Every
    other key is a field the row must have with that value."""
    for key, value in want.items():
        if key == "conditions_include":
            conditions = row.get("conditions")
            if not isinstance(conditions, list) or value not in conditions:
                return False
        elif row.get(key) != value:
            return False
    return True


def _as_expected(answer: Any, expect: dict[str, Any]) -> bool:
    """Whether an answer holds everything the oracle's entry states. The oracle states part of an
    answer: an outcome, and for some entries a field, a reason code, or what each row must hold."""
    if not isinstance(answer, dict):
        return False
    for key, want in expect.items():
        got = answer.get(key)
        if key == "rows":
            if not isinstance(got, list) or len(got) != len(want):
                return False
            if any(not isinstance(g, dict) or not _row_holds(g, w) for g, w in zip(got, want)):
                return False
        elif got != want:
            return False
    return True


async def _token(http: httpx2.AsyncClient, client_id: str | None, secret: str | None, scope: str) -> str | None:
    url = os.getenv("TOOLS_TOKEN_URL")
    if not (url and client_id and secret):
        return None
    try:
        response = await http.post(url, data={"grant_type": "client_credentials", "client_id": client_id,
                                              "client_secret": secret, "scope": scope})
    except httpx2.HTTPError:
        return None
    return response.json().get("access_token") if response.status_code == 200 else None


async def main() -> int:
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client

    log.configure()   # keeps the HTTP library and the SDK's client from writing a URL or a message
    oracle_path = Path(os.environ.get("TOOLS_ORACLE", ""))
    facts_url = os.getenv("TOOLS_FACTS_URL", "").rstrip("/")
    if not oracle_path.is_file() or not facts_url:
        print("not run: TOOLS_ORACLE does not name a file, or TOOLS_FACTS_URL is not set")
        return 3
    oracle = json.loads(oracle_path.read_text())
    entries = [entry for group in GROUPS for entry in oracle.get(group, [])]

    async with httpx2.AsyncClient(timeout=10.0, trust_env=False) as http:
        caller = await _token(http, os.getenv("TOOLS_CHECK_CLIENT_ID"), os.getenv("TOOLS_CHECK_CLIENT_SECRET"),
                              "tools.public")
        own = await _token(http, os.getenv("TOOLS_CLIENT_ID"), os.getenv("TOOLS_CLIENT_SECRET"),
                           os.getenv("TOOLS_FACTS_SCOPE", "facts.read"))
        if caller is None or own is None:
            print(f"not run: no token for {'the caller' if caller is None else 'the door'} "
                  "(its id or secret is not set, or the token endpoint refused)")
            return 3

        identical, differ, failed, unexpected = [], [], [], []
        async with httpx2.AsyncClient(timeout=10.0, trust_env=False,
                                      headers={"authorization": f"Bearer {caller}"}) as door_http:
            async with Client(streamable_http_client(f"{DOOR}/mcp", http_client=door_http),
                              mode="2026-07-28") as client:
                for entry in entries:
                    entry_id, call = entry["id"], entry["call"]
                    try:
                        result = await client.call_tool("lookup_fee", _arguments(call))
                        plain = await http.get(f"{facts_url}/v1/facts/fees", params={**call, "audience": "customer"},
                                               headers={"authorization": f"Bearer {own}"})
                    except Exception as exc:   # one failed call must not hide the others
                        failed.append(f"{entry_id} ({type(exc).__name__})")
                        continue
                    if result.is_error or plain.status_code != 200 or len(result.content) != 1:
                        failed.append(f"{entry_id} (door error={result.is_error}, plain status={plain.status_code})")
                        continue
                    through_text = _literal(result.content[0].text)
                    same = (through_text == _literal(plain.text)
                            and result.structured_content == json.loads(plain.text))
                    (identical if same else differ).append(entry_id)
                    if not _as_expected(result.structured_content, entry.get("expect", {})):
                        unexpected.append(entry_id)

    print(f"oracle entries        {len(entries)}")
    print(f"identical             {len(identical)}")
    print(f"different             {len(differ)}{'  ' + ', '.join(differ) if differ else ''}")
    print(f"could not be compared {len(failed)}{'  ' + ', '.join(failed) if failed else ''}")
    print(f"not what the oracle expects  {len(unexpected)}{'  ' + ', '.join(unexpected) if unexpected else ''}")
    return 0 if len(identical) == len(entries) and not unexpected else 1


if __name__ == "__main__":
    sys.exit(anyio.run(main))
