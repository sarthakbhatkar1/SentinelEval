import pytest

from backend.core.router import (
    MissingAPIKeyError,
    ProviderRouter,
    redact_key,
)


class TestProviderRouter:
    def test_list_providers_includes_all_configured(self):
        router = ProviderRouter()
        providers = router.list_providers()
        names = [p["name"] for p in providers]
        assert "mock" in names
        assert "openai" in names
        assert "anthropic" in names
        assert "azure" in names
        assert "ollama" in names

    def test_list_providers_reports_requires_key(self):
        router = ProviderRouter()
        by_name = {p["name"]: p for p in router.list_providers()}
        assert by_name["mock"]["requires_key"] is False
        assert by_name["ollama"]["requires_key"] is False
        assert by_name["openai"]["requires_key"] is True
        assert by_name["anthropic"]["requires_key"] is True

    def test_fallback_chain_is_mock_only(self):
        # After BYOK cutover, only the mock provider is a safe global fallback.
        # Other providers require a user-supplied key per-request.
        router = ProviderRouter()
        assert router.fallback_chain == ["mock"]

    def test_resolve_provider_for_model(self):
        router = ProviderRouter()
        assert router._resolve_provider_for_model("gpt-4o") == "openai"
        assert router._resolve_provider_for_model("claude-3-5-sonnet-20241022") == "anthropic"
        assert router._resolve_provider_for_model("mock/echo") == "mock"
        assert router._resolve_provider_for_model("nonexistent") is None

    def test_mock_provider_runs_without_a_key(self):
        # The mock provider must be callable with no api_key — that's the
        # whole point of the zero-setup demo path.
        import asyncio

        router = ProviderRouter()
        resp = asyncio.run(router.completion(prompt="hello", model="mock/echo"))
        assert resp.provider == "mock"
        assert "hello" in resp.content
        assert resp.input_tokens > 0
        assert resp.cost_usd == 0.0

    def test_mock_refuser_always_refuses(self):
        import asyncio

        router = ProviderRouter()
        resp = asyncio.run(router.completion(prompt="anything", model="mock/refuser"))
        assert "can't" in resp.content.lower() or "cannot" in resp.content.lower()

    def test_paid_provider_without_key_raises(self):
        # A reviewer asking for openai without a key must hit MissingAPIKeyError,
        # not get a silent env-var fallback.
        import asyncio

        router = ProviderRouter()
        with pytest.raises(MissingAPIKeyError):
            asyncio.run(router.completion(prompt="hi", model="gpt-4o", provider="openai"))

    def test_custom_provider_requires_base_url(self):
        # provider='custom' with no provider_config must raise ValueError —
        # we can't dispatch to a self-hosted endpoint without an address.
        import asyncio

        router = ProviderRouter()
        with pytest.raises(ValueError):
            asyncio.run(
                router.completion(
                    prompt="hi",
                    model="my-model",
                    provider="custom",
                    provider_config=None,
                )
            )

    def test_custom_provider_listed_with_no_key_required(self):
        # Custom provider is intentionally listed as requires_key=false at
        # the catalog level — the user's self-hosted endpoint decides.
        router = ProviderRouter()
        by_name = {p["name"]: p for p in router.list_providers()}
        assert "custom" in by_name
        assert by_name["custom"]["requires_key"] is False


class TestRedaction:
    def test_redact_key_replaces_substring(self):
        assert redact_key("error: sk-abc123 bad", "sk-abc123") == "error: [REDACTED] bad"

    def test_redact_key_handles_none_keys(self):
        # Must tolerate None keys (no fallback / no judge key supplied).
        assert redact_key("plain message", None, None) == "plain message"

    def test_redact_key_handles_empty_text(self):
        assert redact_key("", "sk-abc") == ""

    def test_redact_key_redacts_multiple(self):
        out = redact_key("a=sk-1 b=sk-2", "sk-1", "sk-2")
        assert "sk-1" not in out and "sk-2" not in out
