"""Model providers. `mock` is the default and makes no network calls.

The Anthropic provider uses only the standard library (urllib) so there is no SDK
to audit; it reads the key from ANTHROPIC_API_KEY and never logs it.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class Completion:
    text: str
    model: str | None
    input_tokens: int
    output_tokens: int
    latency_ms: int


class ProviderError(RuntimeError):
    pass


def estimate_tokens(text: str) -> int:
    """Rough pre-call estimate (≈4 chars/token) used only for budget checks."""
    return max(1, len(text) // 4)


class MockProvider:
    """Deterministic placeholder output. Proves orchestration mechanics; produces no research."""

    name = "mock"

    def complete(self, system: str, user: str, model: str, max_tokens: int) -> Completion:
        digest = hashlib.sha256((system + "\x00" + user).encode()).hexdigest()[:16]
        text = (
            "MOCK OUTPUT — NOT RESEARCH. No model was called.\n"
            f"would-be model: {model}\n"
            f"prompt sha256 prefix: {digest}\n"
        )
        return Completion(text, None, estimate_tokens(system + user), estimate_tokens(text), 0)


class AnthropicProvider:
    name = "anthropic"
    API_URL = "https://api.anthropic.com/v1/messages"
    API_VERSION = "2023-06-01"

    def __init__(self, timeout_seconds: int = 300) -> None:
        self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set; refusing live run (use --provider mock).")
        # Deliberately a KAV-specific variable, so a stray ANTHROPIC_BASE_URL can't redirect calls.
        self.url = os.environ.get("KAV_ANTHROPIC_URL", self.API_URL)
        self.timeout = timeout_seconds

    def complete(self, system: str, user: str, model: str, max_tokens: int) -> Completion:
        body = json.dumps({
            "model": model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }).encode()
        request = urllib.request.Request(
            self.url,
            data=body,
            method="POST",
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": self.API_VERSION,
            },
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise ProviderError(f"HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"network error: {exc.reason}") from exc
        latency = int((time.monotonic() - started) * 1000)
        text = "".join(block.get("text", "") for block in payload.get("content", []) if block.get("type") == "text")
        usage = payload.get("usage", {})
        return Completion(
            text=text,
            model=payload.get("model", model),
            input_tokens=int(usage.get("input_tokens", 0)),
            output_tokens=int(usage.get("output_tokens", 0)),
            latency_ms=latency,
        )


def make_provider(name: str, timeout_seconds: int = 300):
    if name == "mock":
        return MockProvider()
    if name == "anthropic":
        return AnthropicProvider(timeout_seconds)
    raise ProviderError(f"unknown provider {name!r}")
