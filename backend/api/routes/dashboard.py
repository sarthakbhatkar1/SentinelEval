from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, desc, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import EvalRun, LLMLog
from backend.schemas.api import APIResponse

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("", response_model=APIResponse)
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    # Last 5 eval runs
    runs_stmt = select(EvalRun).order_by(desc(EvalRun.created_at)).limit(5)
    runs_result = await db.execute(runs_stmt)
    recent_runs = [
        {
            "run_id": str(r.run_id),
            "suite_name": r.suite_name,
            "model": r.model,
            "provider": r.provider,
            "score": r.score,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in runs_result.scalars().all()
    ]

    # Guardrail hit rate (last 24h)
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    total_logs_stmt = select(func.count()).select_from(LLMLog).where(LLMLog.created_at >= since)
    total_logs = (await db.execute(total_logs_stmt)).scalar() or 0

    blocked_logs_stmt = (
        select(func.count())
        .select_from(LLMLog)
        .where(LLMLog.created_at >= since, LLMLog.status == "guardrail_blocked")
    )
    blocked_logs = (await db.execute(blocked_logs_stmt)).scalar() or 0

    guardrail_hit_rate = round(blocked_logs / total_logs, 4) if total_logs > 0 else 0.0

    # Avg latency per provider
    latency_stmt = (
        select(LLMLog.provider, func.avg(LLMLog.latency_ms).label("avg_latency"))
        .where(LLMLog.status == "success")
        .group_by(LLMLog.provider)
    )
    latency_result = await db.execute(latency_stmt)
    avg_latency = [
        {"provider": row.provider, "avg_latency_ms": round(row.avg_latency, 2)}
        for row in latency_result.all()
    ]

    # Total cost
    cost_stmt = select(func.sum(LLMLog.cost_usd)).select_from(LLMLog)
    total_cost = (await db.execute(cost_stmt)).scalar() or 0.0

    return APIResponse(
        data={
            "recent_runs": recent_runs,
            "guardrail_hit_rate_24h": guardrail_hit_rate,
            "total_calls_24h": total_logs,
            "blocked_calls_24h": blocked_logs,
            "avg_latency_by_provider": avg_latency,
            "total_cost_usd": round(total_cost, 6),
        }
    )
