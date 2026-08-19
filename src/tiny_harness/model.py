from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


class Model(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> str: ...


@dataclass
class OpenAICompatibleModel:
    """Small client for providers that implement POST /chat/completions."""

    base_url: str
    api_key: str
    model: str
    timeout: int = 90

    @classmethod
    def from_env(cls) -> "OpenAICompatibleModel":
        missing = [
            name
            for name in ("HARNESS_API_BASE", "HARNESS_API_KEY", "HARNESS_MODEL")
            if not os.getenv(name)
        ]
        if missing:
            raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")
        return cls(
            base_url=os.environ["HARNESS_API_BASE"].rstrip("/"),
            api_key=os.environ["HARNESS_API_KEY"],
            model=os.environ["HARNESS_MODEL"],
        )

    def complete(self, messages: list[dict[str, str]]) -> str:
        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"Model API returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach model API: {exc.reason}") from exc
        try:
            return payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Provider returned an incompatible response") from exc


class ScriptedModel:
    """Deterministic model used only by unit tests."""

    def __init__(self, responses: list[str]):
        self.responses = iter(responses)

    def complete(self, messages: list[dict[str, str]]) -> str:
        return next(self.responses)

