"""LiteLLM 1.88.1 OpenAI-compatible chat client.

Endpoints pinned from the deployment's own OpenAPI spec plus the user's
working curl against it:

    POST {base_url}/v1/chat/completions   body: {model, messages, ...}
    GET  {base_url}/v1/models             list available model ids
    GET  {base_url}/health/liveliness     unauthenticated connectivity check

Auth header is configurable (LiteLLMConfig.auth_header). The spec's declared
security scheme is `APIKeyHeader` named `x-litellm-api-key`, but the
demonstrated-working path authenticates with a Tapis JWT under
`X-Tapis-Token` -- the pod evidently maps that at ingress -- so that is the
default. On a 401 with a TapisTokenManager attached, the client re-mints
once and retries; without one, or on a second 401, it raises.

No `openai` SDK: the auth header this deployment actually uses isn't
something the SDK models, and a thin `requests` POST keeps the request body
directly inspectable, which matters for `enable_thinking: False` -- the
spec's chat body schema has no `chat_template_kwargs` field, so that flag
rides as an unmodeled passthrough key that LiteLLM forwards to the
provider. Building the body as a plain dict here means nothing strips it.
"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

from ..config import LiteLLMConfig
from .tapis_auth import TapisTokenManager


class LiteLLMError(RuntimeError):
    pass


class LiteLLMClient:
    def __init__(
        self,
        config: LiteLLMConfig | None = None,
        token_manager: TapisTokenManager | None = None,
        *,
        static_api_key: str | None = None,
    ):
        self.config = config or LiteLLMConfig()
        self.token_manager = token_manager
        self.static_api_key = static_api_key
        self._session = requests.Session()

        if self.config.auth_header.lower() == "x-tapis-token" and token_manager is None:
            raise ValueError("X-Tapis-Token auth requires a TapisTokenManager")
        if self.config.auth_header.lower() != "x-tapis-token" and static_api_key is None:
            raise ValueError(f"auth_header={self.config.auth_header!r} requires static_api_key")

    def _auth_value(self) -> str:
        if self.token_manager is not None:
            return self.token_manager.token
        return self.static_api_key  # type: ignore[return-value]

    def _headers(self) -> dict[str, str]:
        return {"Content-Type": "application/json", self.config.auth_header: self._auth_value()}

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.config.base_url}{path}"
        resp = self._session.post(
            url, headers=self._headers(), json=body, timeout=self.config.request_timeout
        )
        if resp.status_code == 401 and self.token_manager is not None:
            self.token_manager.invalidate()
            resp = self._session.post(
                url, headers=self._headers(), json=body, timeout=self.config.request_timeout
            )
        if resp.status_code != 200:
            raise LiteLLMError(f"POST {path} -> HTTP {resp.status_code}: {resp.text[:500]}")
        return resp.json()

    def _get(self, path: str, *, authenticated: bool = True) -> dict[str, Any]:
        url = f"{self.config.base_url}{path}"
        headers = self._headers() if authenticated else {}
        resp = self._session.get(url, headers=headers, timeout=self.config.request_timeout)
        if resp.status_code == 401 and authenticated and self.token_manager is not None:
            self.token_manager.invalidate()
            headers = self._headers()
            resp = self._session.get(url, headers=headers, timeout=self.config.request_timeout)
        if resp.status_code != 200:
            raise LiteLLMError(f"GET {path} -> HTTP {resp.status_code}: {resp.text[:500]}")
        return resp.json()

    # -- public API --------------------------------------------------------

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> str:
        """Returns the assistant message content as a string."""
        body: dict[str, Any] = {
            "model": model or self.config.generator_model,
            "messages": messages,
        }
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if extra:
            body.update(extra)  # passthrough keys (e.g. enable_thinking) survive untouched

        response = self._post("/v1/chat/completions", body)
        try:
            return response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LiteLLMError(f"Unexpected chat completion shape: {response!r}") from exc

    def list_models(self) -> list[str]:
        response = self._get("/v1/models")
        return [entry["id"] for entry in response.get("data", [])]

    def health_liveliness(self) -> bool:
        try:
            self._get("/health/liveliness", authenticated=False)
            return True
        except LiteLLMError:
            return False


# ---------------------------------------------------------------------------
# Defensive JSON extraction from an LLM's response text.
# ---------------------------------------------------------------------------

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Strip markdown fences, then scan for the first balanced JSON object
    and parse it. Returns None on any failure -- a parse failure must read
    as "the model left this field null", never as a crash, to faithfully
    reproduce abstention behavior rather than losing a whole card to one
    malformed response.
    """
    if not text:
        return None

    fence_match = _FENCE_RE.search(text)
    candidate = fence_match.group(1) if fence_match else text

    start = candidate.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(candidate)):
        char = candidate[i]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(candidate[start : i + 1])
                except json.JSONDecodeError:
                    return None
                return parsed if isinstance(parsed, dict) else None
    return None
