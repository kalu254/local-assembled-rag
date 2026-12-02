"""The model: Ollama's chat with tools, on loopback (plan.md). Nothing else is called.

The model's part is to say which lookup to make. What it returns is checked by the hooks before
anything is done with it.
"""
import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx2


class ModelError(Exception):
    """The model gave no usable reply. `code` is safe to log and to return."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Reply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0


class Model(Protocol):
    async def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply: ...


class OllamaModel:
    def __init__(self, *, http: httpx2.AsyncClient, url: str, model: str, temperature: float, seed: int,
                 num_ctx: int, keep_alive: str):
        self._http = http
        self._url = url.rstrip("/") + "/api/chat"
        self._model = model
        self._options = {"temperature": temperature, "seed": seed, "num_ctx": num_ctx}
        # A bare number must go to Ollama as a JSON number; "30m" stays a string.
        try:
            self._keep_alive: str | int = int(keep_alive)
        except ValueError:
            self._keep_alive = keep_alive

    async def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        body = {"model": self._model, "messages": messages, "tools": tools, "stream": False,
                "options": self._options, "keep_alive": self._keep_alive}
        try:
            response = await self._http.post(self._url, json=body)
        except httpx2.TimeoutException as exc:
            raise ModelError("model_timeout") from exc
        except httpx2.HTTPError as exc:
            raise ModelError("model_unreachable") from exc
        if response.status_code != 200:
            raise ModelError("model_failed")
        try:
            data = response.json()
            message = data["message"]
            calls = [_tool_call(raw) for raw in message.get("tool_calls") or []]
            return Reply(text=message.get("content") or "", tool_calls=calls,
                         prompt_tokens=int(data.get("prompt_eval_count") or 0),
                         completion_tokens=int(data.get("eval_count") or 0))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ModelError("model_malformed") from exc


def _tool_call(raw: dict[str, Any]) -> ToolCall:
    function = raw["function"]
    arguments = function.get("arguments") or {}
    if isinstance(arguments, str):
        arguments = json.loads(arguments)
    if not isinstance(arguments, dict) or not isinstance(function["name"], str):
        raise TypeError("tool call")
    return ToolCall(name=function["name"], arguments=arguments)
