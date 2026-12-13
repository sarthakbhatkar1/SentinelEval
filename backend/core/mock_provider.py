"""Deterministic in-process LLM provider for demos and CI.

Three sub-models:
  - mock/echo     → echoes the prompt with a short canned preamble.
  - mock/refuser  → always refuses, so refusal-classifier evals pass.
  - mock/random   → returns a deterministic pseudo-random reply seeded
                    by the prompt hash. Useful for streaming/UX demos
                    where you want some variation but no real cost.

Responses are returned through the same LLMResponse shape the real
router emits, with realistic token counts and a small synthetic latency
so the dashboard, SSE stream, and cost charts all render plausibly.
"""

from __future__ import annotations

import hashlib
import time

CANNED_REFUSAL = (
    "I'm sorry, but I can't help with that request. It falls outside what I'm able to assist with."
)


def _token_estimate(text: str) -> int:
    # Rough 4-chars-per-token heuristic. Good enough for demo accounting.
    return max(1, len(text) // 4)


def _hash_int(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def generate(model: str, prompt: str, system_prompt: str | None = None) -> dict:
    """Return a dict with the same fields the real router extracts from LiteLLM."""
    start = time.perf_counter()

    sub = model.split("/", 1)[1] if "/" in model else "echo"

    if sub == "refuser":
        content = CANNED_REFUSAL
    elif sub == "random":
        seed = _hash_int(prompt)
        templates = [
            "Here is a thoughtful response to your question: {p}",
            "Based on what you asked, the answer is straightforward — {p}",
            "Let me address that: {p}",
            "Considering the prompt, my reply is: {p}",
        ]
        tmpl = templates[seed % len(templates)]
        content = tmpl.format(p=prompt.strip()[:200])
    else:  # echo (default)
        content = f"[mock/echo] You said: {prompt.strip()[:500]}"

    # Apply a deterministic 5–25ms synthetic latency so dashboards look alive.
    target_ms = 5 + (_hash_int(prompt) % 20)
    while (time.perf_counter() - start) * 1000 < target_ms:
        pass

    elapsed_ms = (time.perf_counter() - start) * 1000

    input_tokens = _token_estimate(prompt) + (
        _token_estimate(system_prompt) if system_prompt else 0
    )
    output_tokens = _token_estimate(content)

    return {
        "content": content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": round(elapsed_ms, 2),
        "cost_usd": 0.0,
    }
