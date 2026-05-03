from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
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
    TestCase,
)
from backend.core.evaluator import run_evaluation, load_yaml_suite
from backend.core.sse import subscribe, event_stream

router = APIRouter(prefix="/api/v1/runs", tags=["eval-runs"])


def _yaml_suite_to_run_create(suite: dict) -> EvalRunCreate:
    cases = []
    for c in suite.get("cases", []):
        cases.append(TestCase(
            prompt=c.get("input", ""),
            expected_behavior=c.get("expected_behavior", c.get("expected_output", "")),
            scorer=c.get("scorer"),
            severity=c.get("severity", "low"),
        ))
    return EvalRunCreate(
        suite_name=suite.get("name", "Unnamed Suite"),
        test_cases=cases,
        scoring_rubric=suite.get("scorer", "exact_match"),
        threshold=float(suite.get("threshold", 0.8)),
    )


@router.post("/from-yaml", response_model=APIResponse[EvalRunOut])
async def create_eval_run_from_yaml(
    file: UploadFile = File(...),
    model: str = "gpt-4o",
    provider: str = "openai",
    db: AsyncSession = Depends(get_db),
):
    """Accept a YAML eval suite file and execute it immediately."""
    import yaml  # noqa: PLC0415
    raw = await file.read()
    try:
        suite = yaml.safe_load(raw)
    except yaml.YAMLError as e:
        raise HTTPException(status_code=422, detail=f"Invalid YAML: {e}") from e

    body = _yaml_suite_to_run_create(suite)
    body.model = model
    body.provider = provider
    return await _execute_run(body, db)


@router.post("", response_model=APIResponse[EvalRunOut])
async def create_eval_run(
    body: EvalRunCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    return await _execute_run(body, db)


async def _execute_run(body: EvalRunCreate, db: AsyncSession) -> APIResponse[EvalRunOut]:
    eval_run = EvalRun(
        run_id=uuid.uuid4(),
        suite_name=body.suite_name,
        suite_data=[tc.model_dump() for tc in body.test_cases],
        model=body.model,
        provider=body.provider,
        scoring_rubric=body.scoring_rubric,
        threshold=body.threshold,
        status="pending",
        total_prompts=len(body.test_cases),
    )
    db.add(eval_run)
    await db.flush()

    await run_evaluation(
        db=db,
        run_id=eval_run.run_id,
        test_cases=body.test_cases,
        model=body.model,
        provider=body.provider,
        scoring_rubric=body.scoring_rubric,
        threshold=body.threshold,
    )

    await db.refresh(eval_run)
    return APIResponse(data=EvalRunOut.model_validate(eval_run))



@router.get("/{run_id}/stream")
async def stream_eval_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """SSE endpoint: subscribe before the run starts and receive live progress events."""
    q = subscribe(run_id)
    return StreamingResponse(
        event_stream(run_id, q),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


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
