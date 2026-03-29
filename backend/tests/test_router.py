import pytest

from backend.core.router import ProviderRouter


class TestProviderRouter:
    def test_list_providers(self):
        router = ProviderRouter()
        providers = router.list_providers()
        assert len(providers) >= 4
        names = [p["name"] for p in providers]
        assert "openai" in names
        assert "anthropic" in names
        assert "azure" in names
        assert "ollama" in names

    def test_fallback_chain(self):
        router = ProviderRouter()
        assert len(router.fallback_chain) > 0
        assert router.fallback_chain[0] == "openai"

    def test_provider_order_preferred(self):
        router = ProviderRouter()
        order = router._build_provider_order("gpt-4o", "anthropic")
        assert order[0] == "anthropic"

    def test_provider_order_resolved(self):
        router = ProviderRouter()
        order = router._build_provider_order("gpt-4o", None)
        assert "openai" in order

    def test_provider_models(self):
        router = ProviderRouter()
        providers = router.providers
        assert "gpt-4o" in providers["openai"]["models"]

    def test_resolve_provider(self):
        router = ProviderRouter()
        assert router._resolve_provider_for_model("gpt-4o") == "openai"
        assert router._resolve_provider_for_model("claude-3-5-sonnet-20241022") == "anthropic"
        assert router._resolve_provider_for_model("nonexistent") is None
