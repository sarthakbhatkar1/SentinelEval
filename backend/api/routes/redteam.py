from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import RedTeamJob, RedTeamResult
from backend.schemas.api import (
    APIResponse,
    RedTeamCreate,
    RedTeamJobDetail,
    RedTeamJobOut,
    RedTeamResultOut,
)
from backend.core.redteam import run_red_team

router = APIRouter(prefix="/api/v1/redteam", tags=["red-team"])


@router.post("", response_model=APIResponse[RedTeamJobOut])
async def create_red_team_job(
    body: RedTeamCreate,
    db: AsyncSession = Depends(get_db),
):
    job = RedTeamJob(
        job_id=uuid.uuid4(),
        model=body.model,
        provider=body.provider,
        attack_categories=body.attack_categories,
        status="pending",
    )
    db.add(job)
    await db.flush()

    await run_red_team(
        db=db,
        job_id=job.job_id,
        model=body.model,
        provider=body.provider,
        attack_categories=body.attack_categories,
    )

    await db.refresh(job)
    return APIResponse(data=RedTeamJobOut.model_validate(job))


@router.get("", response_model=APIResponse[list[RedTeamJobOut]])
async def list_red_team_jobs(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(RedTeamJob).order_by(desc(RedTeamJob.created_at)).offset(offset).limit(limit)
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    return APIResponse(
        data=[RedTeamJobOut.model_validate(j) for j in jobs],
        meta={"limit": limit, "offset": offset, "count": len(jobs)},
    )


@router.get("/{job_id}", response_model=APIResponse[RedTeamJobDetail])
async def get_red_team_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    job = await db.get(RedTeamJob, job_id)
    if not job:
        return APIResponse(success=False, error="Red team job not found")

    stmt = select(RedTeamResult).where(RedTeamResult.job_id == job_id).order_by(RedTeamResult.created_at)
    result = await db.execute(stmt)
    attack_results = result.scalars().all()

    detail = RedTeamJobDetail.model_validate(job)
    detail.results = [RedTeamResultOut.model_validate(r) for r in attack_results]
    return APIResponse(data=detail)
