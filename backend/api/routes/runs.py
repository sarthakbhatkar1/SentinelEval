from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.database import get_db
from backend.models.tables import EvalRun, PromptResult
from backend.schemas.api import (
    APIResponse,
    EvalRunCreate,
    EvalRunDetail,
    EvalRunOut,
    PromptResultOut,
)
from backend.core.evaluator import run_evaluation

router = APIRouter(prefix="/api/v1/runs", tags=["eval-runs"])


@router.post("", response_model=APIResponse[EvalRunOut])
async def create_eval_run(
    body: EvalRunCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    eval_run = EvalRun(
        run_id=uuid.uuid4(),
        suite_name=body.suite_name,
        suite_data=[tc.model_dump() for tc in body.test_cases],
        model=body.model,
        provider=body.provider,
        scoring_rubric=body.scoring_rubric,
        status="pending",
        total_prompts=len(body.test_cases),
    )
    db.add(eval_run)
    await db.flush()

    # Run evaluation inline for simplicity (could be background task with Redis in v2)
    await run_evaluation(
        db=db,
        run_id=eval_run.run_id,
        test_cases=body.test_cases,
        model=body.model,
        provider=body.provider,
        scoring_rubric=body.scoring_rubric,
    )

    await db.refresh(eval_run)
    return APIResponse(data=EvalRunOut.model_validate(eval_run))


@router.get("", response_model=APIResponse[list[EvalRunOut]])
async def list_eval_runs(
    limit: int = 50,
    offset: int = 0,
    provider: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(EvalRun).order_by(desc(EvalRun.created_at)).offset(offset).limit(limit)
    if provider:
        stmt = stmt.where(EvalRun.provider == provider)
    result = await db.execute(stmt)
    runs = result.scalars().all()
    return APIResponse(
        data=[EvalRunOut.model_validate(r) for r in runs],
        meta={"limit": limit, "offset": offset, "count": len(runs)},
    )


@router.get("/{run_id}", response_model=APIResponse[EvalRunDetail])
async def get_eval_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    eval_run = await db.get(EvalRun, run_id)
    if not eval_run:
        return APIResponse(success=False, error="Run not found")

    stmt = select(PromptResult).where(PromptResult.run_id == run_id).order_by(PromptResult.created_at)
    result = await db.execute(stmt)
    prompt_results = result.scalars().all()

    detail = EvalRunDetail.model_validate(eval_run)
    detail.results = [PromptResultOut.model_validate(pr) for pr in prompt_results]
    return APIResponse(data=detail)
