from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any

import litellm

from backend.config.settings import get_settings, load_providers_config

logger = logging.getLogger(__name__)

litellm.drop_params = True


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    raw: dict = field(default_factory=dict)


class ProviderRouter:
    def __init__(self) -> None:
        self._config = load_providers_config()
        self._defaults = self._config.get("defaults", {})
        self._fallback_chain: list[str] = self._config.get("fallback_chain", [])
        self._providers = {p["name"]: p for p in self._config.get("providers", [])}

    @property
    def providers(self) -> dict[str, Any]:
        return self._providers

    @property
    def fallback_chain(self) -> list[str]:
        return self._fallback_chain

    def list_providers(self) -> list[dict[str, Any]]:
        results = []
        for name, prov in self._providers.items():
            env_key = prov.get("env_key", "")
            available = bool(os.getenv(env_key, "")) if env_key else True
            results.append({
                "name": name,
                "models": prov.get("models", []),
                "available": available,
            })
        return results

    def _resolve_provider_for_model(self, model: str) -> str | None:
        for name, prov in self._providers.items():
            if model in prov.get("models", []):
                return name
        return None

    async def completion(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        system_prompt: str | None = None,
        timeout: int | None = None,
    ) -> LLMResponse:
        model = model or self._defaults.get("model", "gpt-4o")
        temperature = temperature if temperature is not None else self._defaults.get("temperature", 0.0)
        max_tokens = max_tokens or self._defaults.get("max_tokens", 2048)
        timeout = timeout or self._defaults.get("timeout", 30)

        providers_to_try = self._build_provider_order(model, provider)

        last_error: Exception | None = None
        for prov_name in providers_to_try:
            try:
                return await self._call_provider(
                    prompt=prompt,
                    model=model,
                    provider=prov_name,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    system_prompt=system_prompt,
                    timeout=timeout,
                )
            except Exception as e:
                logger.warning("Provider %s failed for model %s: %s", prov_name, model, e)
                last_error = e
                continue

        raise RuntimeError(
            f"All providers failed for model {model}. Last error: {last_error}"
        )

    def _build_provider_order(self, model: str, preferred: str | None) -> list[str]:
        order: list[str] = []
        if preferred and preferred in self._providers:
            order.append(preferred)

        resolved = self._resolve_provider_for_model(model)
        if resolved and resolved not in order:
            order.append(resolved)

        for fb in self._fallback_chain:
            if fb not in order:
                order.append(fb)

        return order

    async def _call_provider(
        self,
        prompt: str,
        model: str,
        provider: str,
        temperature: float,
        max_tokens: int,
        system_prompt: str | None,
        timeout: int,
    ) -> LLMResponse:
        settings = get_settings()
        prov_config = self._providers.get(provider, {})

        optional_params: dict[str, Any] = {}
        if provider == "azure":
            optional_params["api_base"] = settings.azure_api_base
            optional_params["api_version"] = settings.azure_api_version
            optional_params["api_key"] = settings.azure_api_key
        elif provider == "ollama":
            optional_params["api_base"] = settings.ollama_api_base

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start = time.perf_counter()
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **optional_params,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000

        content = response.choices[0].message.content or ""
        usage = response.usage or {}
        input_tokens = getattr(usage, "prompt_tokens", 0) or 0
        output_tokens = getattr(usage, "completion_tokens", 0) or 0

        cost = litellm.completion_cost(completion_response=response) or 0.0

        return LLMResponse(
            content=content,
            model=model,
            provider=provider,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=round(elapsed_ms, 2),
            cost_usd=round(cost, 6),
            raw=response.model_dump() if hasattr(response, "model_dump") else {},
        )


_router: ProviderRouter | None = None


def get_router() -> ProviderRouter:
    global _router
    if _router is None:
        _router = ProviderRouter()
    return _router
