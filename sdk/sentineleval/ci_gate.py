"""CI/CD gate for SentinelEval.

Run via:
    sentineleval gate --suite path/to/suite.yaml --threshold 0.95 --provider openai
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

from sentineleval.client import SentinelEvalClient

logger = logging.getLogger(__name__)


class GateResult:
    def __init__(self, passed: bool, score: float, threshold: float, run_id: str) -> None:
        self.passed = passed
        self.score = score
        self.threshold = threshold
        self.run_id = run_id

    def __str__(self) -> str:
        status = "PASS" if self.passed else "FAIL"
        return (
            f"SentinelEval Gate [{status}] "
            f"score={self.score:.4f} threshold={self.threshold:.2f} "
            f"run_id={self.run_id}"
        )


def run_gate(
    suite_path: str | Path,
    threshold: float = 0.9,
    model: str = "gpt-4o",
    provider: str = "openai",
    base_url: str = "http://localhost:8000",
    api_key: str | None = None,
    exit_on_fail: bool = True,
) -> GateResult:
    """Run the CI gate: execute a suite and fail if score < threshold.

    Args:
        suite_path: Path to the YAML eval suite file.
        threshold: Minimum passing score (0.0-1.0).
        model: LLM model to evaluate.
        provider: LLM provider name.
        base_url: SentinelEval API base URL.
        api_key: Optional API key for authentication.
        exit_on_fail: If True, calls sys.exit(1) on failure.

    Returns:
        GateResult with pass/fail status.
    """
    client = SentinelEvalClient(base_url=base_url, api_key=api_key)

    logger.info("Running gate with suite=%s threshold=%.2f model=%s", suite_path, threshold, model)

    response = client.run_yaml_suite(
        yaml_path=str(suite_path),
        model=model,
        provider=provider,
    )

    run_data = response.get("data", {})
    score = float(run_data.get("score") or 0.0)
    run_id = str(run_data.get("run_id", "unknown"))
    gate_passed = score >= threshold

    result = GateResult(
        passed=gate_passed,
        score=score,
        threshold=threshold,
        run_id=run_id,
    )

    if gate_passed:
        logger.info("%s", result)
    else:
        logger.error("%s", result)
        if exit_on_fail:
            sys.exit(1)

    return result
