"""Background-task executor for eval runs and red-team jobs.

The HTTP route writes the EvalRun row, schedules `execute_run_in_background`
via FastAPI's BackgroundTasks, and returns immediately. The background task
then opens its OWN AsyncSession (the request's session is closed once the
response is sent) and drives the evaluator to completion, catching any
unrecoverable error and marking the run as `failed` with a sanitized
message.

Why this exists:
- Long evals (100 prompts × 2s each) exceed Railway / nginx proxy timeouts
  if executed inside the request.
- The SSE stream + frontend polling UI is only useful if the POST returns
  *before* the run finishes.
- Treating every long-running operation through the same wrapper means
  errors always land on the row in a structured way, instead of bubbling
  to the user as a 500.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.evaluator import run_evaluation
from backend.core.redteam import run_red_team
from backend.core.router import MissingAPIKeyError, redact_key
from backend.core.sse import publish_done
from backend.models.database import async_session
from backend.models.tables import EvalRun, RedTeamJob
from backend.schemas.api import EvalRunCreate, RedTeamCreate

logger = logging.getLogger(__name__)


async def execute_run_in_background(run_id: uuid.UUID, body: EvalRunCreate) -> None:
    """Drive a single eval run to completion in its own DB session."""
    async with async_session() as db:
        try:
            await run_evaluation(
                db=db,
                run_id=run_id,
                test_cases=body.test_cases,
                model=body.model,
                provider=body.provider,
                scoring_rubric=body.scoring_rubric,
                threshold=body.threshold,
                api_key=body.api_key or None,
                temperature=body.temperature,
                max_tokens=body.max_tokens,
                system_prompt=body.system_prompt,
                fallback_model=body.fallback_model,
                fallback_provider=body.fallback_provider,
                fallback_api_key=body.fallback_api_key or None,
                judge_api_key=body.judge_api_key or None,
                guardrail_config=(
                    body.guardrail_config.model_dump() if body.guardrail_config else None
                ),
                provider_config=(
                    body.provider_config.model_dump() if body.provider_config else None
                ),
            )
            await db.commit()
        except MissingAPIKeyError as e:
            await _mark_run_failed(db, run_id, str(e), body)
        except Exception as e:
            safe = redact_key(
                str(e),
                body.api_key,
                body.fallback_api_key,
                body.judge_api_key,
            )
            logger.exception("Run %s failed in background: %s", run_id, safe)
            await _mark_run_failed(db, run_id, safe, body)


async def execute_redteam_in_background(job_id: uuid.UUID, body: RedTeamCreate) -> None:
    """Drive a single red-team job to completion in its own DB session."""
    async with async_session() as db:
        try:
            await run_red_team(
                db=db,
                job_id=job_id,
                model=body.model,
                provider=body.provider,
                attack_categories=body.attack_categories,
                api_key=body.api_key or None,
                guardrail_config=(
                    body.guardrail_config.model_dump() if body.guardrail_config else None
                ),
                provider_config=(
                    body.provider_config.model_dump() if body.provider_config else None
                ),
            )
            await db.commit()
        except Exception as e:
            safe = redact_key(str(e), body.api_key)
            logger.exception("Red-team job %s failed in background: %s", job_id, safe)
            await _mark_redteam_failed(db, job_id, safe)


async def _mark_run_failed(
    db: AsyncSession, run_id: uuid.UUID, error_message: str, body: EvalRunCreate
) -> None:
    """Write terminal failed-state for an eval run, then signal SSE subscribers."""
    try:
        await db.rollback()
        await db.execute(
            update(EvalRun)
            .where(EvalRun.run_id == run_id)
            .values(
                status="failed",
                error_message=error_message[:5000],  # cap so we don't blow up the row
                completed_at=datetime.now(timezone.utc),
            )
        )
        await db.commit()
    except Exception:
        logger.exception("Could not persist failed state for run %s", run_id)
    finally:
        # Always release any SSE subscribers so the UI stops spinning.
        publish_done(run_id)


async def _mark_redteam_failed(
    db: AsyncSession, job_id: uuid.UUID, error_message: str
) -> None:
    try:
        await db.rollback()
        await db.execute(
            update(RedTeamJob)
            .where(RedTeamJob.job_id == job_id)
            .values(
                status="failed",
                completed_at=datetime.now(timezone.utc),
            )
        )
        await db.commit()
        logger.info("Marked red-team job %s as failed: %s", job_id, error_message)
    except Exception:
        logger.exception("Could not persist failed state for red-team job %s", job_id)


async def reset_orphaned_runs() -> None:
    """Mark `pending` or `running` runs as failed at startup.

    If uvicorn crashed or was redeployed mid-run, the row stays stuck in
    `running` forever and the UI spinner never stops. This recovers
    cleanly on the next boot.
    """
    async with async_session() as db:
        try:
            result = await db.execute(
                select(EvalRun.run_id).where(EvalRun.status.in_(["pending", "running"]))
            )
            orphaned = result.scalars().all()
            if not orphaned:
                return
            await db.execute(
                update(EvalRun)
                .where(EvalRun.status.in_(["pending", "running"]))
                .values(
                    status="failed",
                    error_message="Run interrupted by server restart.",
                    completed_at=datetime.now(timezone.utc),
                )
            )
            await db.execute(
                update(RedTeamJob)
                .where(RedTeamJob.status.in_(["pending", "running"]))
                .values(
                    status="failed",
                    completed_at=datetime.now(timezone.utc),
                )
            )
            await db.commit()
            logger.warning("Reset %d orphaned run(s) to 'failed' on startup", len(orphaned))
        except Exception:
            logger.exception("Could not reset orphaned runs on startup")
