from __future__ import annotations

from fastapi import APIRouter

from backend.core.guardrails import get_guardrails
from backend.schemas.api import (
    APIResponse,
    GuardrailCheckRequest,
    GuardrailCheckResponse,
    GuardrailResult,
)

router = APIRouter(prefix="/api/v1/guardrails", tags=["guardrails"])


@router.post("/check", response_model=APIResponse[GuardrailCheckResponse])
async def check_guardrails(body: GuardrailCheckRequest):
    engine = get_guardrails()
    checks = engine.run_all_checks(body.text, direction=body.direction)

    results = [
        GuardrailResult(
            check_name=c.check_name,
            passed=c.passed,
            reason=c.reason,
            severity=c.severity,
        )
        for c in checks
    ]

    all_passed = all(r.passed for r in results)
    return APIResponse(
        data=GuardrailCheckResponse(all_passed=all_passed, results=results)
    )
