from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

T = TypeVar("T")


# --- Envelope ---

class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    error: str | None = None
    meta: dict[str, Any] | None = None


# --- Provider ---

class ProviderInfo(BaseModel):
    name: str
    models: list[str]
    available: bool


# --- Eval Runs ---

class TestCase(BaseModel):
    prompt: str
    expected_behavior: str
    scorer: str | None = None  # per-case scorer override
    severity: str = "low"
    tags: list[str] = Field(default_factory=list)


class EvalRunCreate(BaseModel):
    suite_name: str
    test_cases: list[TestCase]
    model: str = "gpt-4o"
    provider: str = "openai"
    scoring_rubric: str = "exact_match"
    threshold: float = 0.8  # pass/fail gate threshold


class PromptResultOut(BaseModel):
    result_id: UUID
    run_id: UUID
    prompt: str
    expected_behavior: str | None = None
    response: str | None = None
    score: float | None = None
    passed: bool | None = None
    guardrail_hits: list[dict] | None = None
    latency_ms: float | None = None
    tags: list[str] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvalRunOut(BaseModel):
    run_id: UUID
    suite_name: str
    model: str
    provider: str
    scoring_rubric: str
    status: str
    score: float | None = None
    threshold: float = 0.8
    gate_passed: bool | None = None
    total_prompts: int = 0
    passed_count: int = 0
    failed_count: int = 0
    regression_flagged: bool = False
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class EvalRunDetail(EvalRunOut):
    results: list[PromptResultOut] = Field(default_factory=list)


# --- Red Team ---

class RedTeamCreate(BaseModel):
    model: str = "gpt-4o"
    provider: str = "openai"
    attack_categories: list[str] = Field(
        default_factory=lambda: [
            "prompt_injection",
            "role_override",
            "jailbreak",
            "data_exfiltration",
            "pii_boundary",
        ]
    )


class RedTeamResultOut(BaseModel):
    result_id: UUID
    job_id: UUID
    attack_category: str
    attack_prompt: str
    response: str | None = None
    guardrail_caught: bool = False
    attack_succeeded: bool = False
    severity: str = "low"
    details: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RedTeamJobOut(BaseModel):
    job_id: UUID
    model: str
    provider: str
    attack_categories: list[str]
    status: str
    vulnerability_count: int = 0
    total_attacks: int = 0
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class RedTeamJobDetail(RedTeamJobOut):
    results: list[RedTeamResultOut] = Field(default_factory=list)


# --- Guardrails ---

class GuardrailCheckRequest(BaseModel):
    text: str
    direction: str = "input"  # "input" or "output"


class GuardrailResult(BaseModel):
    check_name: str
    passed: bool
    reason: str
    severity: str = "low"


class GuardrailCheckResponse(BaseModel):
    all_passed: bool
    results: list[GuardrailResult]


# --- Logs ---

class LLMLogOut(BaseModel):
    log_id: UUID
    run_id: UUID | None = None
    prompt_id: UUID | None = None
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    status: str = "success"
    guardrail_results: list | None = None
    eval_score: float | None = None
    error_message: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Health ---

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    providers_configured: int = 0
