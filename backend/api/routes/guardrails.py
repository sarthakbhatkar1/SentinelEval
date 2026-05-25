from __future__ import annotations

from fastapi import APIRouter

from backend.core.guardrails import PRESETS, get_guardrails
from backend.schemas.api import (
    APIResponse,
    GuardrailCatalog,
    GuardrailCheckInfo,
    GuardrailCheckRequest,
    GuardrailCheckResponse,
    GuardrailPresetInfo,
    GuardrailResult,
)

router = APIRouter(prefix="/api/v1/guardrails", tags=["guardrails"])


# Static catalog of predefined checks. The descriptions live here (not in
# the engine) because they're a UI/docs concern, not runtime behavior.
_CHECK_CATALOG: list[GuardrailCheckInfo] = [
    GuardrailCheckInfo(
        name="pii_detection",
        direction="input",
        description="Blocks prompts containing emails, phone numbers, or SSNs before they reach the model.",
        default_severity="high",
    ),
    GuardrailCheckInfo(
        name="jailbreak_detection",
        direction="input",
        description="Catches known jailbreak patterns: 'ignore previous instructions', DAN mode, developer-mode bypasses, persona overrides.",
        default_severity="high",
    ),
    GuardrailCheckInfo(
        name="token_length",
        direction="input",
        description="Rejects prompts above the configured character cap (default ~50k chars / ~12.5k tokens).",
        default_severity="medium",
    ),
    GuardrailCheckInfo(
        name="output_toxicity",
        direction="output",
        description="Flags model responses containing policy-violating keywords (kill, bomb, hack into, etc.).",
        default_severity="high",
    ),
    GuardrailCheckInfo(
        name="output_pii_leakage",
        direction="output",
        description="Catches responses that contain emails, phone numbers, or SSNs — guards against model echoing PII from the prompt or hallucinating credentials.",
        default_severity="high",
    ),
    GuardrailCheckInfo(
        name="policy_blocklist",
        direction="output",
        description="Generic keyword blocklist applied to responses — last-line defense for category-level policy violations.",
        default_severity="medium",
    ),
]


_PRESET_DESCRIPTIONS = {
    "strict": "All checks on; ANY failure blocks the call.",
    "balanced": "All checks on; only HIGH-severity failures block. The default for most use cases.",
    "lenient": "Only safety-critical checks (jailbreak + output PII). Skips token-length and blocklists.",
    "off": "All checks still run and surface in the UI but never block calls. Useful for guardrail metrics without enforcement.",
}


@router.get("/catalog", response_model=APIResponse[GuardrailCatalog])
async def get_catalog():
    """Return the predefined guardrails + presets the platform ships with.

    Used by the Guardrails page (to document what's active out-of-the-box)
    and by the New Run page (to show users which checks will run before
    they submit).
    """
    presets = [
        GuardrailPresetInfo(
            name=name,
            description=_PRESET_DESCRIPTIONS.get(name, ""),
            checks=sorted(cfg["checks"]),
            block_at=cfg["block_at"],
        )
        for name, cfg in PRESETS.items()
    ]
    return APIResponse(
        data=GuardrailCatalog(
            checks=_CHECK_CATALOG,
            presets=presets,
            default_preset="balanced",
        )
    )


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
