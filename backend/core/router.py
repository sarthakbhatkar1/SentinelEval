from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import litellm

from backend.config.settings import get_settings, load_providers_config
from backend.core.mock_provider import generate as mock_generate

logger = logging.getLogger(__name__)

litellm.drop_params = True


class MissingAPIKeyError(RuntimeError):
    """Raised when a provider needs a BYOK key and none was supplied."""


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    # `raw` removed intentionally — LiteLLM raw responses can echo request
    # metadata including api_key headers in some provider implementations.
    # See SECURITY.md ("Why we drop raw provider responses").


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
            requires_key = bool(prov.get("requires_key", True))
            # A provider is "available" if no key required, or if the user
            # will supply one per-request. We can't know that at list time,
            # so requires_key is the more useful signal for the UI.
            results.append(
                {
                    "name": name,
                    "models": prov.get("models", []),
                    "requires_key": requires_key,
                    "description": prov.get("description", ""),
                    # Kept for backwards-compat with older clients.
                    "available": True,
                }
            )
        return results

    def _resolve_provider_for_model(self, model: str) -> str | None:
        if model.startswith("mock/"):
            return "mock"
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
        # BYOK — used only for this call, never stored or logged.
        # Required for any provider whose config has `requires_key: true`.
        api_key: str | None = None,
        fallback_model: str | None = None,
        fallback_provider: str | None = None,
        fallback_api_key: str | None = None,
        # Custom-provider params. Forwarded to LiteLLM when provider == "custom".
        # base_url / headers / extra_params are NOT persisted; only sanitized
        # metadata (base_url + header names) is stored on the EvalRun row.
        provider_config: dict | None = None,
    ) -> LLMResponse:
        model = model or self._defaults.get("model", "mock/echo")
        temperature = (
            temperature if temperature is not None else self._defaults.get("temperature", 0.0)
        )
        max_tokens = max_tokens or self._defaults.get("max_tokens", 2048)
        timeout = timeout or self._defaults.get("timeout", 30)

        resolved_provider = provider or self._resolve_provider_for_model(model) or "mock"

        try:
            return await self._call_provider(
                prompt=prompt,
                model=model,
                provider=resolved_provider,
                temperature=temperature,
                max_tokens=max_tokens,
                system_prompt=system_prompt,
                timeout=timeout,
                api_key=api_key,
                provider_config=provider_config,
            )
        except MissingAPIKeyError:
            # Never silently fall back to a different provider when the user
            # asked for a paid one without a key. That would burn the wrong
            # account / mask the real misconfiguration.
            raise
        except Exception as primary_err:
            logger.warning("Primary provider %s failed: %s", resolved_provider, primary_err)
            if fallback_model:
                fb_provider = (
                    fallback_provider or self._resolve_provider_for_model(fallback_model) or "mock"
                )
                try:
                    return await self._call_provider(
                        prompt=prompt,
                        model=fallback_model,
                        provider=fb_provider,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        system_prompt=system_prompt,
                        timeout=timeout,
                        api_key=fallback_api_key,
                    )
                except Exception as fb_err:
                    raise RuntimeError(
                        f"Both primary ({resolved_provider}/{model}) and fallback "
                        f"({fb_provider}/{fallback_model}) failed. "
                        f"Primary: {primary_err}. Fallback: {fb_err}"
                    ) from fb_err
            raise

    async def _call_provider(
        self,
        prompt: str,
        model: str,
        provider: str,
        temperature: float,
        max_tokens: int,
        system_prompt: str | None,
        timeout: int,
        api_key: str | None = None,
        provider_config: dict | None = None,
    ) -> LLMResponse:
        if provider == "mock":
            return self._call_mock(model, prompt, system_prompt)

        prov_config = self._providers.get(provider, {})
        requires_key = bool(prov_config.get("requires_key", True))

        if requires_key and not api_key:
            raise MissingAPIKeyError(
                f"Provider '{provider}' requires an API key. "
                f"Supply one with the request (api_key field). "
                f"Keys are forwarded to the provider and never persisted."
            )

        settings = get_settings()
        optional_params: dict[str, Any] = {}
        resolved_model = model

        if provider == "custom":
            # Self-hosted / OpenAI-compatible endpoint. The user supplies
            # base_url, headers, and any extra params. We never look at
            # env vars for these.
            if not provider_config or not provider_config.get("base_url"):
                raise ValueError(
                    "provider='custom' requires provider_config.base_url. "
                    "Point this at your self-hosted endpoint (vLLM, TGI, "
                    "LM Studio, etc.)."
                )
            prefix = provider_config.get("litellm_prefix") or "openai"
            # LiteLLM expects "<prefix>/<model>" so it knows which wire format
            # to use against the custom endpoint.
            resolved_model = model if "/" in model else f"{prefix}/{model}"
            optional_params["api_base"] = provider_config["base_url"]
            if api_key:
                optional_params["api_key"] = api_key
            if provider_config.get("headers"):
                optional_params["extra_headers"] = provider_config["headers"]
            if provider_config.get("extra_params"):
                # Merge in things like top_p, presence_penalty, response_format.
                optional_params.update(provider_config["extra_params"])
        elif provider == "azure":
            optional_params["api_base"] = settings.azure_api_base
            optional_params["api_version"] = settings.azure_api_version
            optional_params["api_key"] = api_key
        elif provider == "ollama":
            optional_params["api_base"] = settings.ollama_api_base
            # Ollama needs no key; never pass one even if supplied.
        else:
            optional_params["api_key"] = api_key

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start = time.perf_counter()
        response = await litellm.acompletion(
            model=resolved_model,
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

        try:
            cost = litellm.completion_cost(completion_response=response) or 0.0
        except Exception:
            cost = 0.0

        return LLMResponse(
            content=content,
            model=model,
            provider=provider,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=round(elapsed_ms, 2),
            cost_usd=round(cost, 6),
        )

    def _call_mock(self, model: str, prompt: str, system_prompt: str | None) -> LLMResponse:
        result = mock_generate(model, prompt, system_prompt)
        return LLMResponse(
            content=result["content"],
            model=model,
            provider="mock",
            input_tokens=result["input_tokens"],
            output_tokens=result["output_tokens"],
            latency_ms=result["latency_ms"],
            cost_usd=result["cost_usd"],
        )


_router: ProviderRouter | None = None


def get_router() -> ProviderRouter:
    global _router
    if _router is None:
        _router = ProviderRouter()
    return _router


def reset_router() -> None:
    """Test helper: drop the cached router so providers.yaml is reread."""
    global _router
    _router = None


def redact_key(text: str, *keys: str | None) -> str:
    """Strip any of the supplied API keys from arbitrary text (error messages, logs).

    Always call this before logging or persisting any string that might
    have been built from an exception around a paid-provider call.
    """
    if not text:
        return text
    for k in keys:
        if k:
            text = text.replace(k, "[REDACTED]")
    return text
