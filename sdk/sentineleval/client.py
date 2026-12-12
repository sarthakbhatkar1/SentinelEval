"""SentinelEval API client.

Supports both synchronous (default) and async usage.
"""

from __future__ import annotations

import time
from typing import Any
from uuid import UUID

import httpx

DEFAULT_BASE_URL = "http://localhost:8000"


class SentinelEvalClient:
    """Synchronous HTTP client for the SentinelEval API."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        headers: dict[str, str] = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
        )

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        """Return the server health status."""
        r = self._client.get("/api/v1/health")
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------------
    # Eval runs
    # ------------------------------------------------------------------

    def run_suite(
        self,
        suite_name: str,
        test_cases: list[dict[str, Any]],
        model: str = "gpt-4o",
        provider: str = "openai",
        scoring_rubric: str = "exact_match",
        threshold: float = 0.8,
    ) -> dict[str, Any]:
        """Submit an eval run. Returns immediately; see wait_for_run()."""
        payload = {
            "suite_name": suite_name,
            "test_cases": test_cases,
            "model": model,
            "provider": provider,
            "scoring_rubric": scoring_rubric,
            "threshold": threshold,
        }
        r = self._client.post("/api/v1/runs", json=payload)
        r.raise_for_status()
        return r.json()

    def run_yaml_suite(
        self,
        yaml_path: str,
        model: str = "gpt-4o",
        provider: str = "openai",
        provider_key: str | None = None,
    ) -> dict[str, Any]:
        """Submit a YAML eval suite file."""
        with open(yaml_path, "rb") as f:
            r = self._client.post(
                "/api/v1/runs/from-yaml",
                files={"file": (yaml_path, f, "application/x-yaml")},
                params={"model": model, "provider": provider},
                data={"api_key": provider_key} if provider_key else None,
            )
        r.raise_for_status()
        return r.json()

    def get_run(self, run_id: str | UUID) -> dict[str, Any]:
        r = self._client.get(f"/api/v1/runs/{run_id}")
        r.raise_for_status()
        return r.json()

    def wait_for_run(
        self, run_id: str | UUID, timeout: float = 600.0, interval: float = 0.5
    ) -> dict[str, Any]:
        """Poll until the run is completed or failed and return it."""
        return self._wait(lambda: self.get_run(run_id), f"run {run_id}", timeout, interval)

    def list_runs(self, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        r = self._client.get("/api/v1/runs", params={"limit": limit, "offset": offset})
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------------
    # Providers
    # ------------------------------------------------------------------

    def list_providers(self) -> dict[str, Any]:
        r = self._client.get("/api/v1/providers")
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------------
    # Red team
    # ------------------------------------------------------------------

    def run_redteam(
        self,
        model: str = "gpt-4o",
        provider: str = "openai",
        attack_categories: list[str] | None = None,
        provider_key: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"model": model, "provider": provider}
        if attack_categories:
            payload["attack_categories"] = attack_categories
        if provider_key:
            payload["api_key"] = provider_key
        r = self._client.post("/api/v1/redteam", json=payload)
        r.raise_for_status()
        return r.json()

    def get_redteam_job(self, job_id: str | UUID) -> dict[str, Any]:
        r = self._client.get(f"/api/v1/redteam/{job_id}")
        r.raise_for_status()
        return r.json()

    def wait_for_redteam_job(
        self, job_id: str | UUID, timeout: float = 600.0, interval: float = 0.5
    ) -> dict[str, Any]:
        """Poll until the red-team job is completed or failed and return it."""
        return self._wait(
            lambda: self.get_redteam_job(job_id), f"red-team job {job_id}", timeout, interval
        )

    @staticmethod
    def _wait(fetch, what: str, timeout: float, interval: float) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            response = fetch()
            if not response.get("success", True):
                raise RuntimeError(response.get("error") or f"Could not read {what}")
            if response["data"]["status"] in ("completed", "failed"):
                return response
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out after {timeout:.0f}s waiting for {what}")
            time.sleep(interval)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> SentinelEvalClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


class AsyncSentinelEvalClient:
    """Async HTTP client for the SentinelEval API."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        headers: dict[str, str] = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
        )

    async def run_suite(
        self,
        suite_name: str,
        test_cases: list[dict[str, Any]],
        model: str = "gpt-4o",
        provider: str = "openai",
        scoring_rubric: str = "exact_match",
        threshold: float = 0.8,
    ) -> dict[str, Any]:
        payload = {
            "suite_name": suite_name,
            "test_cases": test_cases,
            "model": model,
            "provider": provider,
            "scoring_rubric": scoring_rubric,
            "threshold": threshold,
        }
        r = await self._client.post("/api/v1/runs", json=payload)
        r.raise_for_status()
        return r.json()

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncSentinelEvalClient:
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()
