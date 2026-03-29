from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.tables import LLMLog

logger = logging.getLogger(__name__)


async def log_llm_call(
    db: AsyncSession,
    *,
    run_id: uuid.UUID | None = None,
    prompt_id: uuid.UUID | None = None,
    model: str = "",
    provider: str = "",
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: float = 0.0,
    cost_usd: float = 0.0,
    status: str = "success",
    guardrail_results: dict | list | None = None,
    eval_score: float | None = None,
    error_message: str | None = None,
) -> LLMLog:
    gr_data: dict[str, Any] | None = None
    if isinstance(guardrail_results, list):
        gr_data = {"checks": guardrail_results}
    elif isinstance(guardrail_results, dict):
        gr_data = guardrail_results

    log_entry = LLMLog(
        log_id=uuid.uuid4(),
        run_id=run_id,
        prompt_id=prompt_id,
        model=model,
        provider=provider,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        status=status,
        guardrail_results=gr_data,
        eval_score=eval_score,
        error_message=error_message,
    )
    db.add(log_entry)
    return log_entry
