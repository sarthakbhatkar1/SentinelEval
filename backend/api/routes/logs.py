from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import LLMLog
from backend.schemas.api import APIResponse, LLMLogOut

router = APIRouter(prefix="/api/v1/logs", tags=["logs"])


@router.get("", response_model=APIResponse[list[LLMLogOut]])
async def list_logs(
    limit: int = Query(50, le=200),
    offset: int = 0,
    model: str | None = None,
    provider: str | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(LLMLog).order_by(desc(LLMLog.created_at)).offset(offset).limit(limit)
    if model:
        stmt = stmt.where(LLMLog.model == model)
    if provider:
        stmt = stmt.where(LLMLog.provider == provider)
    if status:
        stmt = stmt.where(LLMLog.status == status)

    result = await db.execute(stmt)
    logs = result.scalars().all()

    count_stmt = select(func.count()).select_from(LLMLog)
    total = (await db.execute(count_stmt)).scalar() or 0

    return APIResponse(
        data=[LLMLogOut.model_validate(log) for log in logs],
        meta={"limit": limit, "offset": offset, "count": len(logs), "total": total},
    )
