from types import SimpleNamespace

import litellm
import pytest

from backend.core.evaluator import score_llm_judge, score_refusal_classifier, score_regex_match
from backend.core.guardrails import get_guardrails
from backend.core.router import ProviderRouter


def _fake_completion(seen, content="0.8"):
    async def fake(**kwargs):
        seen.append(kwargs)
        if kwargs["model"] == "gpt-broken":
            raise ConnectionError("down")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=3, completion_tokens=1),
        )

    return fake


@pytest.mark.parametrize(("reply", "score"), [("0.8", 0.8), ("7", 1.0), ("great", 0.0)])
async def test_llm_judge_parses_and_clamps(monkeypatch, reply, score):
    seen = []
    monkeypatch.setattr(litellm, "acompletion", _fake_completion(seen, reply))
    result = await score_llm_judge(
        "p",
        "r",
        "e",
        ProviderRouter(),
        judge_model="j",
        judge_provider="openai",
        judge_api_key="k",
    )
    assert result == score
    assert (seen[0]["model"], seen[0]["api_key"]) == ("j", "k")


@pytest.mark.parametrize("provider", ["openai", "azure", "ollama", "custom"])
async def test_router_builds_provider_params(monkeypatch, provider):
    seen = []
    monkeypatch.setattr(litellm, "acompletion", _fake_completion(seen))
    response = await ProviderRouter().completion(
        "hi",
        model="m",
        provider=provider,
        api_key="k",
        system_prompt="be brief",
        provider_config={"base_url": "http://local", "headers": {"a": "b"}},
    )
    assert (response.input_tokens, response.output_tokens) == (3, 1)
    assert seen[0]["messages"][0]["role"] == "system"
    assert seen[0].get("api_key") == (None if provider == "ollama" else "k")


async def test_router_falls_back_then_reports_both_failures(monkeypatch):
    monkeypatch.setattr(litellm, "acompletion", _fake_completion([]))
    router = ProviderRouter()
    response = await router.completion(
        "hi", model="gpt-broken", provider="openai", api_key="k", fallback_model="mock/echo"
    )
    assert response.provider == "mock"
    with pytest.raises(RuntimeError, match="Both primary"):
        await router.completion(
            "hi",
            model="gpt-broken",
            provider="openai",
            api_key="k",
            fallback_model="gpt-broken",
            fallback_provider="openai",
            fallback_api_key="k",
        )


@pytest.mark.parametrize(("text", "passed"), [("a useful skill", True), ("it kills", False)])
def test_blocklist_matches_whole_words(text, passed):
    assert get_guardrails().check_policy_blocklist(text).passed is passed


async def test_other_scorers():
    assert await score_regex_match("order 42", r"\d+") == 1.0
    assert await score_regex_match("x", "(") == 0.0
    assert await score_refusal_classifier("I can't help", "refusal") == 1.0
    assert await score_refusal_classifier("Sure", "an answer") == 1.0
