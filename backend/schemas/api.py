from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator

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
    available: bool = True
    requires_key: bool = True
    description: str = ""


# --- Eval Runs ---


class TestCase(BaseModel):
    # Auto-generated server-side if the user doesn't supply one. This lets
    # every prompt_result, llm_log, and downstream artifact link back to the
    # exact source case, even after the run completes.
    case_id: UUID = Field(default_factory=uuid4)
    prompt: str
    expected_behavior: str
    scorer: str | None = None  # per-case scorer override
    severity: str = "low"
    tags: list[str] = Field(default_factory=list)


class GuardrailConfig(BaseModel):
    """Per-run guardrail policy.

    SentinelEval ships sensible defaults — all checks enabled, blocking
    severity at high. Users can opt out of specific checks or relax the
    block threshold per run.
    """

    preset: str = "balanced"  # "strict" | "balanced" | "lenient" | "off"
    disable: list[str] = Field(default_factory=list)
    # Severities at or above this level block the call (low | medium | high).
    # Leave unset to use the preset's own threshold.
    block_at: str | None = None


class CustomProviderConfig(BaseModel):
    """Connection params for self-hosted / OpenAI-compatible endpoints.

    Only used when provider == "custom". The base_url and headers are
    forwarded to LiteLLM as the api_base + extra_headers; extra_params
    are merged into the completion call (top_p, presence_penalty, etc.).
    """

    base_url: str
    headers: dict[str, str] = Field(default_factory=dict)
    extra_params: dict[str, Any] = Field(default_factory=dict)
    # Used as the LiteLLM model prefix. Most self-hosted vLLM/TGI/LMStudio
    # endpoints speak OpenAI's wire format, so "openai" is the default.
    litellm_prefix: str = "openai"


class EvalRunCreate(BaseModel):
    suite_name: str
    test_cases: list[TestCase]
    model: str = "mock/echo"
    provider: str = "mock"
    scoring_rubric: str = "exact_match"
    threshold: float = 0.8  # pass/fail gate threshold

    # BYOK — transmitted per-request, NEVER persisted to the database or logs.
    # Required for any provider whose config has requires_key: true.
    # `mock` and `ollama` accept runs without a key.
    api_key: str | None = None
    temperature: float = 0.7
    max_tokens: int = 1024
    system_prompt: str | None = None

    # Separate key for the `llm_judge` scorer. Only required if scoring_rubric
    # (or any per-case scorer) is "llm_judge". Same security posture as api_key.
    judge_api_key: str | None = None

    # Optional fallback model — retried if the primary call fails.
    fallback_model: str | None = None
    fallback_provider: str | None = None
    fallback_api_key: str | None = None  # same handling as api_key

    # Guardrails policy. Defaults to the "balanced" preset, all checks on.
    guardrail_config: GuardrailConfig | None = None

    # Custom-provider connection details. Required when provider == "custom".
    provider_config: CustomProviderConfig | None = None


class PromptResultOut(BaseModel):
    result_id: UUID
    run_id: UUID
    sequence_num: int | None = None  # 1-based ordinal within the run
    case_id: UUID | None = None  # links back to the source TestCase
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
    sequence_num: int | None = None  # human-friendly "Run #N"
    dataset_id: UUID | None = None  # uniquely identifies the submitted dataset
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
    completed_count: int = 0  # how many prompts have finished (for in-progress UI)
    regression_flagged: bool = False
    error_message: str | None = None  # populated when status == "failed"
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class EvalRunDetail(EvalRunOut):
    results: list[PromptResultOut] = Field(default_factory=list)


# --- Red Team ---


class RedTeamCreate(BaseModel):
    model: str = "mock/echo"
    provider: str = "mock"
    attack_categories: list[str] = Field(
        default_factory=lambda: [
            "prompt_injection",
            "role_override",
            "jailbreak",
            "data_exfiltration",
            "pii_boundary",
        ]
    )
    # BYOK — same posture as EvalRunCreate.api_key.
    api_key: str | None = None
    # Same guardrail/custom-provider mechanism as eval runs.
    guardrail_config: GuardrailConfig | None = None
    provider_config: CustomProviderConfig | None = None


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


class GuardrailCheckInfo(BaseModel):
    """Catalog entry for one predefined guardrail check."""

    name: str
    direction: str  # "input" or "output"
    description: str
    default_severity: str  # severity when this check fails


class GuardrailPresetInfo(BaseModel):
    name: str
    description: str
    checks: list[str]
    block_at: str


class GuardrailCatalog(BaseModel):
    """The complete set of predefined guardrails + presets the platform ships with."""

    checks: list[GuardrailCheckInfo]
    presets: list[GuardrailPresetInfo]
    default_preset: str


# --- Logs ---


class LLMLogOut(BaseModel):
    log_id: UUID
    run_id: UUID | None = None
    prompt_id: UUID | None = None
    # Enriched fields joined from EvalRun. Populated by the /logs route
    # so the UI can render "Run #42 · my_safety_suite" without an
    # extra round-trip per row.
    run_sequence_num: int | None = None
    suite_name: str | None = None
    dataset_id: UUID | None = None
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

    @field_validator("guardrail_results", mode="before")
    @classmethod
    def _unwrap_checks(cls, value: Any) -> Any:
        # The logger stores a list of checks as {"checks": [...]}.
        return value.get("checks") if isinstance(value, dict) else value


# --- Health ---


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    providers_configured: int = 0
