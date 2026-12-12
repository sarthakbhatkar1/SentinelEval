from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.router import get_router
from backend.core.runner import execute_run_in_background
from backend.core.sse import event_stream, subscribe
from backend.models.database import get_db
from backend.models.tables import EvalRun, LLMLog, PromptResult
from backend.schemas.api import (
    APIResponse,
    EvalRunCreate,
    EvalRunDetail,
    EvalRunOut,
    LLMLogOut,
    PromptResultOut,
    TestCase,
)

router = APIRouter(prefix="/api/v1/runs", tags=["eval-runs"])


def _yaml_suite_to_run_create(suite: dict) -> EvalRunCreate:
    cases = []
    for c in suite.get("cases", []):
        cases.append(
            TestCase(
                prompt=c.get("input", ""),
                expected_behavior=c.get("expected_behavior", c.get("expected_output", "")),
                scorer=c.get("scorer"),
                severity=c.get("severity", "low"),
            )
        )
    return EvalRunCreate(
        suite_name=suite.get("name", "Unnamed Suite"),
        test_cases=cases,
        scoring_rubric=suite.get("scorer", "exact_match"),
        threshold=float(suite.get("threshold", 0.8)),
    )


@router.post("/from-yaml", response_model=APIResponse[EvalRunOut])
async def create_eval_run_from_yaml(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    model: str = "mock/echo",
    provider: str = "mock",
    # BYOK — same semantics as EvalRunCreate: never persisted
    api_key: str = Form(""),
    temperature: float = 0.7,
    max_tokens: int = 1024,
    system_prompt: str | None = None,
    fallback_model: str | None = None,
    fallback_provider: str | None = None,
    fallback_api_key: str = Form(""),
    judge_api_key: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Accept a YAML eval suite file and execute it immediately."""
    import yaml  # noqa: PLC0415

    raw = await file.read()
    try:
        suite = yaml.safe_load(raw)
    except yaml.YAMLError as e:
        raise HTTPException(status_code=422, detail=f"Invalid YAML: {e}") from e

    if not isinstance(suite, dict) or not suite.get("cases"):
        raise HTTPException(status_code=422, detail="Suite needs a non-empty 'cases' list.")

    body = _yaml_suite_to_run_create(suite)
    body.model = model
    body.provider = provider
    body.api_key = api_key or None
    body.temperature = temperature
    body.max_tokens = max_tokens
    body.system_prompt = system_prompt
    body.fallback_model = fallback_model
    body.fallback_provider = fallback_provider
    body.fallback_api_key = fallback_api_key or None
    body.judge_api_key = judge_api_key or None
    return await _execute_run(body, db, background_tasks)


@router.post("", response_model=APIResponse[EvalRunOut])
async def create_eval_run(
    body: EvalRunCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    return await _execute_run(body, db, background_tasks)


def _sanitize_provider_config(pc) -> dict | None:
    """Strip credentials from a CustomProviderConfig before DB persistence.

    We store the base_url + the *names* of any custom headers (not their
    values, which could include bearer tokens) plus extra_params. This
    keeps the run reproducible from an audit standpoint without persisting
    secrets.
    """
    if pc is None:
        return None
    dumped = pc.model_dump() if hasattr(pc, "model_dump") else dict(pc)
    headers = dumped.get("headers") or {}
    dumped["headers"] = {k: "[REDACTED]" for k in headers}
    return dumped


async def _execute_run(
    body: EvalRunCreate,
    db: AsyncSession,
    background_tasks: BackgroundTasks,
) -> APIResponse[EvalRunOut]:
    """Create the EvalRun row + schedule the evaluator to run in the background.

    Returns immediately with status="pending" and the new run_id. The
    client then either subscribes to /runs/{id}/stream (SSE) or polls
    /runs/{id} every ~1.5s — both of those paths actually work now that
    the POST no longer blocks for the duration of the eval.

    Misconfiguration (missing key, bad custom URL) is still surfaced
    synchronously as a 400 — no row is written in that case.
    """
    # Validate BYOK requirements before we write anything to the database.
    # Fail loudly on misconfiguration rather than recording a half-run.
    _validate_byok(body)

    # Each submission produces a unique dataset_id, even if the cases match
    # a prior submission. Identical cases across runs can be correlated via
    # individual case_ids (which the user can supply or we auto-generate).
    dataset_id = uuid.uuid4()
    # Make sure every case has a case_id before we persist `suite_data`.
    cases_payload = []
    for tc in body.test_cases:
        if tc.case_id is None:
            tc.case_id = uuid.uuid4()
        cases_payload.append(tc.model_dump(mode="json"))

    # Human-friendly per-deployment sequence number — Run #1, #2, ...
    # MAX(sequence_num)+1 is a tiny race window under heavy concurrent
    # submission; acceptable here because the UUID is still the source of
    # truth and the seq is only for display.
    max_seq = (await db.execute(select(func.max(EvalRun.sequence_num)))).scalar() or 0

    eval_run = EvalRun(
        run_id=uuid.uuid4(),
        sequence_num=max_seq + 1,
        dataset_id=dataset_id,
        suite_name=body.suite_name,
        suite_data=cases_payload,
        model=body.model,
        provider=body.provider,
        scoring_rubric=body.scoring_rubric,
        guardrail_config=body.guardrail_config.model_dump() if body.guardrail_config else None,
        provider_config=_sanitize_provider_config(body.provider_config),
        threshold=body.threshold,
        status="pending",
        total_prompts=len(body.test_cases),
    )
    db.add(eval_run)
    await db.flush()
    # Commit the parent row before we hand off to the background task —
    # otherwise the background session won't be able to load it.
    await db.commit()
    await db.refresh(eval_run)

    # Schedule the actual evaluator loop. FastAPI runs background tasks
    # AFTER the response is sent, so the client gets its pending row back
    # immediately. `execute_run_in_background` opens its own DB session
    # because this request's session will be closed by then.
    background_tasks.add_task(execute_run_in_background, eval_run.run_id, body)

    return APIResponse(data=EvalRunOut.model_validate(eval_run))


def _validate_byok(body: EvalRunCreate) -> None:
    """Reject the request up-front if BYOK requirements aren't met."""
    provider_router = get_router()
    prov = provider_router.providers.get(body.provider, {})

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

    if prov.get("requires_key", True) and not (body.api_key and body.api_key.strip()):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Provider '{body.provider}' requires an API key. "
                f"Supply api_key in the request body. "
                f"Keys are sent to the provider and never persisted."
            ),
        )

    # llm_judge needs its own key (it calls an LLM to grade).
    rubrics = {body.scoring_rubric} | {
        tc.scorer for tc in body.test_cases if getattr(tc, "scorer", None)
    }
    if "llm_judge" in rubrics and not (body.judge_api_key and body.judge_api_key.strip()):
        raise HTTPException(
            status_code=400,
            detail=(
                "The llm_judge scorer requires a judge_api_key. "
                "Supply one or switch to a deterministic scorer "
                "(exact_match / contains_match / regex_match / refusal_classifier)."
            ),
        )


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
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    def _apply_filters(stmt):
        if provider:
            stmt = stmt.where(EvalRun.provider == provider)
        if status:
            stmt = stmt.where(EvalRun.status == status)
        return stmt

    list_stmt = _apply_filters(
        select(EvalRun).order_by(desc(EvalRun.created_at)).offset(offset).limit(limit)
    )
    result = await db.execute(list_stmt)
    runs = result.scalars().all()

    count_stmt = _apply_filters(select(func.count()).select_from(EvalRun))
    total = (await db.execute(count_stmt)).scalar() or 0

    return APIResponse(
        data=[EvalRunOut.model_validate(r) for r in runs],
        meta={
            "limit": limit,
            "offset": offset,
            "count": len(runs),
            "total": total,
            "has_more": offset + len(runs) < total,
        },
    )


@router.get("/{run_id}", response_model=APIResponse[EvalRunDetail])
async def get_eval_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    eval_run = await db.get(EvalRun, run_id)
    if not eval_run:
        return APIResponse(success=False, error="Run not found")

    # Order by sequence_num so the UI gets cases in submission order, not
    # by created_at which is identical for fast/concurrent runs.
    stmt = (
        select(PromptResult)
        .where(PromptResult.run_id == run_id)
        .order_by(PromptResult.sequence_num.nulls_last(), PromptResult.created_at)
    )
    result = await db.execute(stmt)
    prompt_results = result.scalars().all()

    detail = EvalRunDetail.model_validate(eval_run)
    detail.results = [PromptResultOut.model_validate(pr) for pr in prompt_results]
    return APIResponse(data=detail)


@router.get("/{run_id}/logs", response_model=APIResponse[list[LLMLogOut]])
async def get_run_logs(
    run_id: uuid.UUID,
    limit: int = 100,
    offset: int = 0,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Logs scoped to a single run. Used by RunDetail for live tail + audit.

    `status` filter is useful for "show only the failed calls in this run"
    — the most common drill-down when investigating a failed run.
    """
    eval_run = await db.get(EvalRun, run_id)
    seq = eval_run.sequence_num if eval_run else None
    suite = eval_run.suite_name if eval_run else None
    dataset_id = eval_run.dataset_id if eval_run else None

    def _apply(stmt):
        stmt = stmt.where(LLMLog.run_id == run_id)
        if status:
            stmt = stmt.where(LLMLog.status == status)
        return stmt

    list_stmt = _apply(
        # Order by case sequence within the run — created_at ties on
        # fast runs and looks shuffled in the UI.
        select(LLMLog).order_by(LLMLog.created_at).offset(offset).limit(limit)
    )
    result = await db.execute(list_stmt)
    logs = result.scalars().all()

    enriched: list[LLMLogOut] = []
    for log in logs:
        out = LLMLogOut.model_validate(log)
        out.run_sequence_num = seq
        out.suite_name = suite
        out.dataset_id = dataset_id
        enriched.append(out)

    count_stmt = _apply(select(func.count()).select_from(LLMLog))
    total = (await db.execute(count_stmt)).scalar() or 0

    return APIResponse(
        data=enriched,
        meta={"limit": limit, "offset": offset, "count": len(logs), "total": total},
    )
