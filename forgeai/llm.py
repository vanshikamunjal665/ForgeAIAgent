"""Thin Ollama client. Local-only, schema-constrained, usage-logged."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, TypeVar

import requests
from pydantic import BaseModel, ValidationError

from .config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


@dataclass
class ChatResult:
    value: Any
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int


@dataclass
class ConnectionStatus:
    available: bool
    model: str
    detail: str
    models: list[str] = field(default_factory=list)


class OllamaClient:
    """One model, one endpoint, no cloud fallback.

    qwen3.5 is a thinking model: without ``think: false`` a short JSON reply can
    consume the whole token budget on internal reasoning and return an empty
    message. Thinking is therefore disabled deliberately for deterministic,
    schema-constrained factory calls.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.model = self.settings.forgeai_model
        self.base_url = self.settings.forgeai_base_url.rstrip("/")
        self.calls: list[dict[str, Any]] = []

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.settings.forgeai_timeout,
            )
        except requests.RequestException as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc
        if response.status_code >= 400:
            raise LLMError(f"Ollama HTTP {response.status_code}: {response.text[:400]}")
        try:
            return response.json()
        except ValueError as exc:
            raise LLMError(f"Ollama returned non-JSON: {response.text[:300]}") from exc

    def check(self) -> ConnectionStatus:
        try:
            response = requests.get(
                f"{self.base_url}/api/tags", timeout=min(15.0, self.settings.forgeai_timeout)
            )
            response.raise_for_status()
            names = [str(m.get("name", "")) for m in response.json().get("models", [])]
        except (requests.RequestException, ValueError) as exc:
            return ConnectionStatus(False, self.model, f"Ollama unreachable: {exc}")
        wanted = self.model if ":" in self.model else f"{self.model}:latest"
        if wanted in names or self.model in names:
            return ConnectionStatus(True, self.model, "Ollama reachable; model installed", names)
        return ConnectionStatus(
            False,
            self.model,
            f"Model '{self.model}' not installed. Run: ollama pull {self.model}",
            names,
        )

    def chat(
        self,
        system: str,
        user: str,
        schema: type[T] | None = None,
        *,
        operation: str = "chat",
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> ChatResult:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.settings.forgeai_temperature if temperature is None else temperature,
                "num_ctx": self.settings.forgeai_num_ctx,
                "seed": self.settings.forgeai_seed,
            },
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        if schema is not None:
            payload["format"] = schema.model_json_schema()

        errors: list[str] = []
        for attempt in range(self.settings.forgeai_max_retries + 1):
            started = time.perf_counter()
            try:
                data = self._post(payload)
                message = data.get("message") or {}
                text = str(message.get("content") or "").strip()
                input_tokens = int(data.get("prompt_eval_count") or 0)
                output_tokens = int(data.get("eval_count") or 0)
                if not text:
                    raise LLMError("empty model response")
                value: Any = text
                if schema is not None:
                    try:
                        value = schema.model_validate_json(text)
                    except ValidationError as exc:
                        raise LLMError(f"schema validation failed: {str(exc)[:300]}") from exc
                latency = int((time.perf_counter() - started) * 1000)
                self._log(
                    operation, len(system) + len(user), len(text), input_tokens,
                    output_tokens, latency, True, "", attempt,
                )
                return ChatResult(value, text, input_tokens, output_tokens, latency)
            except LLMError as exc:
                errors.append(str(exc))
                latency = int((time.perf_counter() - started) * 1000)
                self._log(
                    operation, len(system) + len(user), 0, 0, 0, latency, False,
                    str(exc)[:400], attempt,
                )
                if attempt < self.settings.forgeai_max_retries:
                    repair = (
                        "\n\nThe previous reply was unusable. Return ONLY valid JSON that "
                        "matches the requested schema, with no markdown or commentary."
                    )
                    payload["messages"][-1]["content"] = user + repair
        raise LLMError(f"{operation} failed after {len(errors)} attempt(s): {errors[-1]}")

    def _log(
        self, operation: str, prompt_chars: int, output_chars: int,
        input_tokens: int, output_tokens: int, latency_ms: int,
        ok: bool, error: str, attempt: int,
    ) -> None:
        self.calls.append(
            {
                "operation": operation,
                "model": self.model,
                "prompt_chars": prompt_chars,
                "output_chars": output_chars,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "latency_ms": latency_ms,
                "ok": ok,
                "error": error,
                "attempt": attempt,
            }
        )

    def stats(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "api_calls": len(self.calls),
            "failed_calls": sum(1 for c in self.calls if not c["ok"]),
            "input_tokens": sum(c["input_tokens"] for c in self.calls),
            "output_tokens": sum(c["output_tokens"] for c in self.calls),
            "latency_ms": sum(c["latency_ms"] for c in self.calls),
            "operations": sorted({c["operation"] for c in self.calls}),
        }
