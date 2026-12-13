from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.router import get_router
from backend.core.runner import execute_redteam_in_background
from backend.models.database import get_db
from backend.models.tables import RedTeamJob, RedTeamResult
from backend.schemas.api import (
    APIResponse,
    RedTeamCreate,
    RedTeamJobDetail,
    RedTeamJobOut,
    RedTeamResultOut,
)

router = APIRouter(prefix="/api/v1/redteam", tags=["red-team"])


@router.post("", response_model=APIResponse[RedTeamJobOut])
async def create_red_team_job(
    body: RedTeamCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    # Custom provider needs base_url even if no key is required.
    if body.provider == "custom":
        if not body.provider_config or not body.provider_config.base_url:
            raise HTTPException(
                status_code=400,
                detail=(
                    "provider='custom' requires provider_config.base_url "
                    "pointing at your self-hosted endpoint."
                ),
            )

    # BYOK gate — refuse paid providers without a key before we write anything.
    prov = get_router().providers.get(body.provider, {})
    if prov.get("requires_key", True) and not (body.api_key and body.api_key.strip()):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Provider '{body.provider}' requires an API key. "
                f"Red-team jobs make many calls against the target model — "
                f"supply api_key in the request body. Never persisted."
            ),
        )

    job = RedTeamJob(
        job_id=uuid.uuid4(),
        model=body.model,
        provider=body.provider,
        attack_categories=body.attack_categories,
        status="pending",
    )
    db.add(job)
    await db.flush()
    await db.commit()
    await db.refresh(job)

    # Schedule the campaign — 25 calls against a paid provider is the
    # whole reason we can't block the HTTP request here.
    background_tasks.add_task(execute_redteam_in_background, job.job_id, body)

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

    stmt = (
        select(RedTeamResult)
        .where(RedTeamResult.job_id == job_id)
        .order_by(RedTeamResult.created_at)
    )
    result = await db.execute(stmt)
    attack_results = result.scalars().all()

    # Build from the summary schema: the ORM job has its own `results` column
    # (compact summaries) that would not validate as full attack results.
    detail = RedTeamJobDetail(
        **RedTeamJobOut.model_validate(job).model_dump(),
        results=[RedTeamResultOut.model_validate(r) for r in attack_results],
    )
    return APIResponse(data=detail)
