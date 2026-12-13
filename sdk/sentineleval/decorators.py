"""Function and class decorators for automatic LLM evaluation.

Usage:
    @eval_on_call(suite_path="evals/accuracy/qa.yaml", threshold=0.9)
    def my_llm_function(prompt: str) -> str:
        ...
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def eval_on_call(
    suite_path: str | Path,
    threshold: float = 0.8,
    model: str = "gpt-4o",
    provider: str = "openai",
    base_url: str = "http://localhost:8000",
    blocking: bool = False,
) -> Callable:
    """Decorator that triggers an eval suite run after the wrapped function is called.

    The eval runs in the background by default (blocking=False).
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)
            if blocking:
                _run_gate_sync(suite_path, threshold, model, provider, base_url)
            else:
                import threading

                t = threading.Thread(
                    target=_run_gate_sync,
                    args=(suite_path, threshold, model, provider, base_url),
                    daemon=True,
                )
                t.start()
            return result

        return wrapper

    return decorator


def _run_gate_sync(
    suite_path: str | Path,
    threshold: float,
    model: str,
    provider: str,
    base_url: str,
) -> None:
    from sentineleval.ci_gate import run_gate  # noqa: PLC0415

    try:
        run_gate(
            suite_path=suite_path,
            threshold=threshold,
            model=model,
            provider=provider,
            base_url=base_url,
            exit_on_fail=False,
        )
    except Exception as e:
        logger.warning("Background eval run failed: %s", e)
