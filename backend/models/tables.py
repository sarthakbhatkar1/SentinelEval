from __future__ import annotations

import json
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, Boolean, func, TypeDecorator
from sqlalchemy import types as sa_types
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.database import Base


# ---------------------------------------------------------------------------
# Portable column types: use native PG types when available, fall back to
# generic types for SQLite / other dialects.
# ---------------------------------------------------------------------------

class GUID(TypeDecorator):
    """Platform-independent UUID type. Uses PG UUID, stores as CHAR(36) elsewhere."""
    impl = sa_types.CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import UUID as PG_UUID
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(sa_types.CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if not isinstance(value, uuid.UUID):
            return uuid.UUID(value)
        return value


class JSONType(TypeDecorator):
    """Platform-independent JSON type. Uses PG JSONB, stores as TEXT elsewhere."""
    impl = sa_types.Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(sa_types.Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return json.dumps(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, str):
            return json.loads(value)
        return value


class EvalRun(Base):
    __tablename__ = "eval_runs"

    run_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    # Human-friendly per-deployment sequence number. Filled at submission
    # time as MAX(sequence_num)+1. Lets the UI display "Run #42" instead
    # of a 36-char UUID.
    sequence_num: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    # dataset_id identifies the set of test cases submitted for this run.
    # Distinct from run_id so the same dataset can be replayed across runs.
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), nullable=True, index=True
    )
    suite_name: Mapped[str] = mapped_column(String(255))
    suite_data: Mapped[dict] = mapped_column(JSONType(), nullable=True)
    model: Mapped[str] = mapped_column(String(128))
    provider: Mapped[str] = mapped_column(String(64))
    scoring_rubric: Mapped[str] = mapped_column(String(64), default="exact_match")
    # Guardrail policy and custom-provider connection details — stored so
    # an audit / replay can reconstruct exactly how the run was configured.
    # API keys are NEVER persisted; provider_config is stripped of credentials
    # before storage (only base_url, header keys, and extra_params remain).
    guardrail_config: Mapped[dict | None] = mapped_column(JSONType(), nullable=True)
    provider_config: Mapped[dict | None] = mapped_column(JSONType(), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    threshold: Mapped[float] = mapped_column(Float, default=0.8)
    gate_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    total_prompts: Mapped[int] = mapped_column(Integer, default=0)
    passed_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    completed_count: Mapped[int] = mapped_column(Integer, default=0)
    regression_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    # Populated when a background run hits an unrecoverable error
    # (e.g. all provider attempts failed, custom-provider URL is wrong,
    # the BYOK key was rejected). Sanitized via redact_key before writing.
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PromptResult(Base):
    __tablename__ = "prompt_results"

    result_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(GUID(), index=True)
    # 1-based ordinal within this run — so the UI can show "Case #3 of 50"
    # in the order the cases were submitted, instead of by created_at
    # timestamp which is identical for fast runs.
    sequence_num: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Stable link back to the source TestCase.case_id supplied (or generated)
    # at submission time. Lets the UI correlate results across re-runs of
    # the same dataset.
    case_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True, index=True)
    prompt: Mapped[str] = mapped_column(Text)
    expected_behavior: Mapped[str | None] = mapped_column(Text, nullable=True)
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    guardrail_hits: Mapped[list | None] = mapped_column(JSONType(), nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    tags: Mapped[list | None] = mapped_column(JSONType(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RedTeamJob(Base):
    __tablename__ = "redteam_jobs"

    job_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    model: Mapped[str] = mapped_column(String(128))
    provider: Mapped[str] = mapped_column(String(64))
    attack_categories: Mapped[list] = mapped_column(JSONType(), default=list)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    vulnerability_count: Mapped[int] = mapped_column(Integer, default=0)
    total_attacks: Mapped[int] = mapped_column(Integer, default=0)
    results: Mapped[list | None] = mapped_column(JSONType(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RedTeamResult(Base):
    __tablename__ = "redteam_results"

    result_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(GUID(), index=True)
    attack_category: Mapped[str] = mapped_column(String(64))
    attack_prompt: Mapped[str] = mapped_column(Text)
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    guardrail_caught: Mapped[bool] = mapped_column(Boolean, default=False)
    attack_succeeded: Mapped[bool] = mapped_column(Boolean, default=False)
    severity: Mapped[str] = mapped_column(String(16), default="low")
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LLMLog(Base):
    __tablename__ = "llm_logs"

    log_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True, index=True)
    prompt_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    model: Mapped[str] = mapped_column(String(128))
    provider: Mapped[str] = mapped_column(String(64))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="success")
    guardrail_results: Mapped[list | None] = mapped_column(JSONType(), nullable=True)
    eval_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
