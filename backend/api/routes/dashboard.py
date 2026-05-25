from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import EvalRun, LLMLog
from backend.schemas.api import APIResponse

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


# Window string → (timedelta or None for "all-time", human label)
_WINDOWS: dict[str, tuple[timedelta | None, str]] = {
    "24h": (timedelta(hours=24), "last 24 hours"),
    "7d":  (timedelta(days=7),   "last 7 days"),
    "30d": (timedelta(days=30),  "last 30 days"),
    "all": (None,                "all time"),
}


@router.get("", response_model=APIResponse)
async def get_dashboard(
    window: str = Query("all", pattern="^(24h|7d|30d|all)$"),
    db: AsyncSession = Depends(get_db),
):
    """Aggregated dashboard metrics.

    Default window is "all" so a fresh deployment or a portfolio review
    shows the platform's full activity instead of a screen full of zeros.
    Narrower windows (24h / 7d / 30d) are picker-driven from the UI.
    """
    delta, window_label = _WINDOWS.get(window, _WINDOWS["all"])
    since = datetime.now(timezone.utc) - delta if delta else None

    def _scoped(stmt, time_col):
        if since is not None:
            stmt = stmt.where(time_col >= since)
        return stmt

    # Last 5 eval runs — always all-time so the user can see the most
    # recent activity regardless of the selected window.
    runs_stmt = select(EvalRun).order_by(desc(EvalRun.created_at)).limit(5)
    runs_result = await db.execute(runs_stmt)
    recent_runs = [
        {
            "run_id": str(r.run_id),
            "sequence_num": r.sequence_num,
            "suite_name": r.suite_name,
            "model": r.model,
            "provider": r.provider,
            "score": r.score,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in runs_result.scalars().all()
    ]

    # Total + guardrail-blocked log counts in the window.
    total_logs = (
        await db.execute(_scoped(select(func.count()).select_from(LLMLog), LLMLog.created_at))
    ).scalar() or 0
    blocked_logs = (
        await db.execute(
            _scoped(
                select(func.count())
                .select_from(LLMLog)
                .where(LLMLog.status == "guardrail_blocked"),
                LLMLog.created_at,
            )
        )
    ).scalar() or 0
    guardrail_hit_rate = round(blocked_logs / total_logs, 4) if total_logs > 0 else 0.0

    # Avg latency per provider — scoped to window AND status=success.
    # Exclude `mock`: its latency is synthetic (5–25 ms hash-seeded sleep),
    # and now that mock is the demo default it would otherwise dominate
    # the chart for any reviewer who clicks through.
    latency_stmt = _scoped(
        select(LLMLog.provider, func.avg(LLMLog.latency_ms).label("avg_latency"))
        .where(LLMLog.status == "success", LLMLog.provider != "mock")
        .group_by(LLMLog.provider),
        LLMLog.created_at,
    )
    latency_result = await db.execute(latency_stmt)
    avg_latency = [
        {"provider": row.provider, "avg_latency_ms": round(row.avg_latency, 2)}
        for row in latency_result.all()
    ]

    # Cost — scoped to the window. Also break down per-provider so the
    # headline number isn't the only thing the user sees.
    total_cost = (
        await db.execute(
            _scoped(select(func.sum(LLMLog.cost_usd)).select_from(LLMLog), LLMLog.created_at)
        )
    ).scalar() or 0.0
    cost_by_provider_stmt = _scoped(
        select(LLMLog.provider, func.sum(LLMLog.cost_usd).label("cost"))
        .group_by(LLMLog.provider),
        LLMLog.created_at,
    )
    cost_by_provider = [
        {"provider": row.provider, "cost_usd": round(float(row.cost or 0.0), 6)}
        for row in (await db.execute(cost_by_provider_stmt)).all()
    ]

    # Provider comparison over completed runs, scoped to the window.
    # Exclude `mock` — its scores reflect whatever the canned response
    # happens to match against, not real-model quality, so leaving it in
    # would mislead anyone reading the comparison chart.
    prov_stmt = _scoped(
        select(
            EvalRun.provider,
            func.avg(EvalRun.score).label("avg_score"),
            func.count(EvalRun.run_id).label("runs"),
            func.sum(case((EvalRun.gate_passed.is_(True), 1), else_=0)).label("passed"),
        )
        .where(
            EvalRun.status == "completed",
            EvalRun.score.isnot(None),
            EvalRun.provider != "mock",
        )
        .group_by(EvalRun.provider),
        EvalRun.created_at,
    )
    prov_result = await db.execute(prov_stmt)
    provider_comparison = [
        {
            "provider": row.provider,
            "avg_score": round(float(row.avg_score), 4),
            "runs": row.runs,
            "pass_rate": round((row.passed / row.runs) * 100, 1) if row.runs else 0.0,
        }
        for row in prov_result.all()
    ]

    # Active runs — pending or running, regardless of window (it's a
    # "right now" stat).
    active_runs = (
        await db.execute(
            select(func.count()).select_from(EvalRun).where(
                EvalRun.status.in_(["pending", "running"])
            )
        )
    ).scalar() or 0

    return APIResponse(
        data={
            "window": window,
            "window_label": window_label,
            "recent_runs": recent_runs,
            "active_runs": active_runs,
            "guardrail_hit_rate": guardrail_hit_rate,
            "total_calls": total_logs,
            "blocked_calls": blocked_logs,
            "avg_latency_by_provider": avg_latency,
            "total_cost_usd": round(float(total_cost), 6),
            "cost_by_provider": cost_by_provider,
            "provider_comparison": provider_comparison,
            # Back-compat keys so any older client still renders something.
            "total_calls_24h": total_logs,
            "blocked_calls_24h": blocked_logs,
            "guardrail_hit_rate_24h": guardrail_hit_rate,
        }
    )
