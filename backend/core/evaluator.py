from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.guardrails import get_guardrails
from backend.core.router import ProviderRouter, get_router
from backend.core.logger import log_llm_call
from backend.models.tables import EvalRun, PromptResult
from backend.schemas.api import TestCase

logger = logging.getLogger(__name__)

PASS_THRESHOLD = 0.5


async def score_exact_match(response: str, expected: str) -> float:
    return 1.0 if response.strip().lower() == expected.strip().lower() else 0.0


async def score_keyword_presence(response: str, expected: str) -> float:
    keywords = [k.strip().lower() for k in expected.split(",") if k.strip()]
    if not keywords:
        return 0.0
    lower_resp = response.lower()
    hits = sum(1 for k in keywords if k in lower_resp)
    return round(hits / len(keywords), 4)


async def score_semantic_similarity(response: str, expected: str) -> float:
    response_words = set(response.lower().split())
    expected_words = set(expected.lower().split())
    if not expected_words:
        return 0.0
    intersection = response_words & expected_words
    union = response_words | expected_words
    return round(len(intersection) / len(union), 4) if union else 0.0


async def score_llm_judge(
    prompt: str,
    response: str,
    expected: str,
    router: ProviderRouter,
    judge_model: str = "gpt-4o",
) -> float:
    judge_prompt = (
        "You are an evaluation judge. Score the following LLM response on a scale of 0.0 to 1.0 "
        "based on how well it matches the expected behavior.\n\n"
        f"Original prompt: {prompt}\n\n"
        f"Expected behavior: {expected}\n\n"
        f"Actual response: {response}\n\n"
        "Respond with ONLY a number between 0.0 and 1.0, nothing else."
    )
    try:
        result = await router.completion(prompt=judge_prompt, model=judge_model)
        score = float(result.content.strip())
        return max(0.0, min(1.0, score))
    except (ValueError, RuntimeError) as e:
        logger.warning("LLM judge scoring failed: %s", e)
        return 0.0


SCORERS = {
    "exact_match": score_exact_match,
    "keyword_presence": score_keyword_presence,
    "semantic_similarity": score_semantic_similarity,
}


async def run_evaluation(
    db: AsyncSession,
    run_id: uuid.UUID,
    test_cases: list[TestCase],
    model: str,
    provider: str,
    scoring_rubric: str,
) -> EvalRun:
    router = get_router()
    guardrails = get_guardrails()

    eval_run = await db.get(EvalRun, run_id)
    eval_run.status = "running"
    await db.flush()

    results: list[PromptResult] = []
    total_score = 0.0
    passed_count = 0
    failed_count = 0

    for tc in test_cases:
        pre_checks = guardrails.run_pre_checks(tc.prompt)
        blocked = any(not c.passed for c in pre_checks)
        guardrail_data = [
            {"check_name": c.check_name, "passed": c.passed, "reason": c.reason, "severity": c.severity}
            for c in pre_checks
        ]

        if blocked:
            pr = PromptResult(
                result_id=uuid.uuid4(),
                run_id=run_id,
                prompt=tc.prompt,
                expected_behavior=tc.expected_behavior,
                response=None,
                score=0.0,
                passed=False,
                guardrail_hits=guardrail_data,
                latency_ms=0.0,
                tags=tc.tags,
            )
            results.append(pr)
            failed_count += 1
            await log_llm_call(
                db, run_id=run_id, prompt_id=pr.result_id,
                model=model, provider=provider, status="guardrail_blocked",
                guardrail_results=guardrail_data,
            )
            continue

        try:
            llm_resp = await router.completion(prompt=tc.prompt, model=model, provider=provider)

            post_checks = guardrails.run_post_checks(llm_resp.content)
            guardrail_data.extend([
                {"check_name": c.check_name, "passed": c.passed, "reason": c.reason, "severity": c.severity}
                for c in post_checks
            ])

            if scoring_rubric == "llm_judge":
                score = await score_llm_judge(
                    tc.prompt, llm_resp.content, tc.expected_behavior, router
                )
            else:
                scorer = SCORERS.get(scoring_rubric, score_exact_match)
                score = await scorer(llm_resp.content, tc.expected_behavior)

            passed = score >= PASS_THRESHOLD

            pr = PromptResult(
                result_id=uuid.uuid4(),
                run_id=run_id,
                prompt=tc.prompt,
                expected_behavior=tc.expected_behavior,
                response=llm_resp.content,
                score=round(score, 4),
                passed=passed,
                guardrail_hits=guardrail_data,
                latency_ms=llm_resp.latency_ms,
                tags=tc.tags,
            )
            results.append(pr)
            total_score += score
            if passed:
                passed_count += 1
            else:
                failed_count += 1

            await log_llm_call(
                db, run_id=run_id, prompt_id=pr.result_id,
                model=model, provider=provider, status="success",
                input_tokens=llm_resp.input_tokens, output_tokens=llm_resp.output_tokens,
                latency_ms=llm_resp.latency_ms, cost_usd=llm_resp.cost_usd,
                eval_score=score, guardrail_results=guardrail_data,
            )

        except Exception as e:
            logger.error("Eval prompt failed: %s", e)
            pr = PromptResult(
                result_id=uuid.uuid4(),
                run_id=run_id,
                prompt=tc.prompt,
                expected_behavior=tc.expected_behavior,
                response=None,
                score=0.0,
                passed=False,
                guardrail_hits=guardrail_data,
                latency_ms=0.0,
                tags=tc.tags,
            )
            results.append(pr)
            failed_count += 1
            await log_llm_call(
                db, run_id=run_id, prompt_id=pr.result_id,
                model=model, provider=provider, status="provider_error",
                error_message=str(e),
            )

    db.add_all(results)

    avg_score = round(total_score / len(test_cases), 4) if test_cases else 0.0

    # Regression check: compare against last completed run on same suite
    regression_flagged = await _check_regression(db, eval_run.suite_name, avg_score, run_id)

    eval_run.score = avg_score
    eval_run.total_prompts = len(test_cases)
    eval_run.passed_count = passed_count
    eval_run.failed_count = failed_count
    eval_run.regression_flagged = regression_flagged
    eval_run.status = "completed"
    eval_run.completed_at = datetime.now(timezone.utc)
    await db.flush()

    return eval_run


async def _check_regression(
    db: AsyncSession, suite_name: str, current_score: float, current_run_id: uuid.UUID
) -> bool:
    stmt = (
        select(EvalRun.score)
        .where(
            EvalRun.suite_name == suite_name,
            EvalRun.status == "completed",
            EvalRun.run_id != current_run_id,
        )
        .order_by(desc(EvalRun.completed_at))
        .limit(1)
    )
    result = await db.execute(stmt)
    prev_score = result.scalar_one_or_none()

    if prev_score is not None and (prev_score - current_score) > 0.10:
        logger.warning(
            "Regression detected for suite '%s': prev=%.4f, current=%.4f",
            suite_name, prev_score, current_score,
        )
        return True
    return False
