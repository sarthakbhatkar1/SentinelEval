from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import EvalRun, LLMLog
from backend.schemas.api import APIResponse, LLMLogOut

router = APIRouter(prefix="/api/v1/logs", tags=["logs"])


_SORT_MAP = {
    # Default: most recent first. Used by the global Logs page.
    "recent": (desc(LLMLog.created_at),),
    # Group logs by run, newest run first, then by case sequence within
    # the run. Lets a user scan run-by-run instead of mixing providers.
    "by_run": (desc(EvalRun.sequence_num).nulls_last(), asc(LLMLog.created_at)),
    "provider": (asc(LLMLog.provider), desc(LLMLog.created_at)),
    "status": (asc(LLMLog.status), desc(LLMLog.created_at)),
    "latency": (desc(LLMLog.latency_ms),),
    "cost": (desc(LLMLog.cost_usd),),
}


@router.get("", response_model=APIResponse[list[LLMLogOut]])
async def list_logs(
    limit: int = Query(50, le=200),
    offset: int = 0,
    model: str | None = None,
    provider: str | None = None,
    status: str | None = None,
    run_id: UUID | None = None,
    sort: str = Query("by_run", pattern="^(recent|by_run|provider|status|latency|cost)$"),
    db: AsyncSession = Depends(get_db),
):
    """List LLM call logs, enriched with the parent run's sequence_num + suite_name.

    The default sort is `by_run` because the most common question users ask
    is "show me what happened in *this run*", not "show me the absolute
    most recent call across the whole system." If you want the latter,
    pass `sort=recent`.
    """

    def _apply_filters(stmt):
        if model:
            stmt = stmt.where(LLMLog.model == model)
        if provider:
            stmt = stmt.where(LLMLog.provider == provider)
        if status:
            stmt = stmt.where(LLMLog.status == status)
        if run_id is not None:
            stmt = stmt.where(LLMLog.run_id == run_id)
        return stmt

    # LEFT JOIN to EvalRun — some logs (standalone guardrail checks,
    # red-team attacks) have no run_id; LEFT JOIN keeps them in the result.
    sort_cols = _SORT_MAP.get(sort, _SORT_MAP["by_run"])
    stmt = (
        select(
            LLMLog,
            EvalRun.sequence_num.label("run_sequence_num"),
            EvalRun.suite_name.label("suite_name"),
            EvalRun.dataset_id.label("dataset_id"),
        )
        .join(EvalRun, EvalRun.run_id == LLMLog.run_id, isouter=True)
        .order_by(*sort_cols)
        .offset(offset)
        .limit(limit)
    )
    stmt = _apply_filters(stmt)
    rows = (await db.execute(stmt)).all()

    enriched: list[LLMLogOut] = []
    for log, seq, suite, dataset_id in rows:
        out = LLMLogOut.model_validate(log)
        out.run_sequence_num = seq
        out.suite_name = suite
        out.dataset_id = dataset_id
        enriched.append(out)

    count_stmt = _apply_filters(select(func.count()).select_from(LLMLog))
    total = (await db.execute(count_stmt)).scalar() or 0

    return APIResponse(
        data=enriched,
        meta={
            "limit": limit,
            "offset": offset,
            "count": len(enriched),
            "total": total,
            "sort": sort,
        },
    )
