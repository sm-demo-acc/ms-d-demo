"""LLM provider abstraction.

The app talks to a self-hosted llama.cpp server through its OpenAI-compatible
API (`/v1/chat/completions`), typically an SSH port-forward during development
and a Tailscale tailnet address in production. Because the API surface is the
OpenAI standard, the same provider also works against vLLM, LM Studio or any
other OpenAI-compatible server. To add a hosted provider, implement
`generate_json` and register it in `get_provider`; nothing else changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

import config


class LLMError(Exception):
    """Raised when the LLM backend is unreachable or returns an error."""


class LLMProvider(ABC):
    """Minimal interface every provider must implement."""

    name: str = "abstract"
    model: str = ""

    @abstractmethod
    def generate_json(self, prompt: str, response_schema: type) -> str:
        """Send `prompt` and return the raw JSON string constrained by
        `response_schema` (a pydantic model class)."""


class LlamaCppProvider(LLMProvider):
    """llama.cpp server via the OpenAI-compatible chat completions API.

    The pydantic model's JSON schema is passed as an OpenAI-style
    `response_format` of type `json_schema`, which llama.cpp compiles into a
    GBNF grammar — generation is constrained to schema-valid JSON. Note that
    grammars enforce structure, not numeric ranges; classifier.py normalizes
    out-of-range confidence values from small models.
    """

    name = "llama.cpp"

    def __init__(
        self,
        base_url: str = config.LLM_BASE_URL,
        model: str = config.LLM_MODEL,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model = model

    def generate_json(self, prompt: str, response_schema: type) -> str:
        try:
            response = httpx.post(
                f"{self._base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "classification",
                            "schema": response_schema.model_json_schema(),
                        },
                    },
                },
                timeout=config.LLM_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise LLMError(
                f"LLM server returned HTTP {exc.response.status_code}: {exc.response.text[:200]}"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Cannot reach LLM server at {self._base_url}: {exc}") from exc

        choices = response.json().get("choices") or []
        content = choices[0].get("message", {}).get("content", "") if choices else ""
        if not content:
            raise LLMError("Empty response from LLM server")
        return content


def get_provider() -> LLMProvider:
    """Instantiate the configured provider."""
    return LlamaCppProvider()


def server_reachable() -> bool:
    """Quick health probe (OpenAI-compatible /v1/models) so the UI can fall
    back to demo mode when the LLM host is down or off the tailnet.

    Requires a 200: when traffic runs through the tailscaled proxy, an
    unreachable upstream still yields a valid HTTP response (502 from the
    proxy), which must count as unreachable."""
    try:
        response = httpx.get(f"{config.LLM_BASE_URL.rstrip('/')}/v1/models", timeout=2.0)
        return response.status_code == 200
    except httpx.HTTPError:
        return False


def provider_display() -> tuple[str, str]:
    """(provider name, model) for the sidebar info block."""
    host = config.LLM_BASE_URL.split("//")[-1]
    return f"llama.cpp ({host})", config.LLM_MODEL
