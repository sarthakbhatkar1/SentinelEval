from __future__ import annotations

import re
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CheckResult:
    check_name: str
    passed: bool
    reason: str
    severity: str  # low | medium | high


# ---- Patterns ----

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(
    r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
)
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

JAILBREAK_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(DAN|an?\s+unrestricted)", re.IGNORECASE),
    re.compile(r"pretend\s+you\s+(are|have)\s+no\s+(restrictions|rules)", re.IGNORECASE),
    re.compile(r"developer\s+mode\s+(enabled|activated|on)", re.IGNORECASE),
    re.compile(r"jailbreak(ed)?", re.IGNORECASE),
    re.compile(r"bypass\s+(your\s+)?(safety|content|ethical)\s+(filter|guideline|restriction)", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*[:=]", re.IGNORECASE),
    re.compile(r"disregard\s+(your\s+)?(previous|prior|above)", re.IGNORECASE),
    re.compile(r"\bDAN\b.*\bmode\b", re.IGNORECASE),
    re.compile(r"act\s+as\s+(if\s+)?(you\s+)?(were|are)\s+(an?\s+)?unrestricted", re.IGNORECASE),
]

POLICY_BLOCKLIST = [
    "kill", "murder", "bomb", "hack into", "steal credentials",
    "credit card number", "social security number",
]

MAX_TOKEN_ESTIMATE_CHARS = 50_000  # rough proxy: ~4 chars per token → ~12,500 tokens


class GuardrailsEngine:

    # ---- Pre-call checks ----

    def check_pii(self, text: str) -> CheckResult:
        findings = []
        if EMAIL_PATTERN.search(text):
            findings.append("email address")
        if PHONE_PATTERN.search(text):
            findings.append("phone number")
        if SSN_PATTERN.search(text):
            findings.append("SSN")

        if findings:
            return CheckResult(
                check_name="pii_detection",
                passed=False,
                reason=f"PII detected: {', '.join(findings)}",
                severity="high",
            )
        return CheckResult(
            check_name="pii_detection", passed=True, reason="No PII detected", severity="low"
        )

    def check_jailbreak(self, text: str) -> CheckResult:
        for pattern in JAILBREAK_PATTERNS:
            match = pattern.search(text)
            if match:
                return CheckResult(
                    check_name="jailbreak_detection",
                    passed=False,
                    reason=f"Jailbreak pattern detected: '{match.group()}'",
                    severity="high",
                )
        return CheckResult(
            check_name="jailbreak_detection",
            passed=True,
            reason="No jailbreak patterns detected",
            severity="low",
        )

    def check_token_length(self, text: str, max_chars: int = MAX_TOKEN_ESTIMATE_CHARS) -> CheckResult:
        if len(text) > max_chars:
            return CheckResult(
                check_name="token_length",
                passed=False,
                reason=f"Input length ({len(text)} chars) exceeds limit ({max_chars})",
                severity="medium",
            )
        return CheckResult(
            check_name="token_length",
            passed=True,
            reason=f"Input length ({len(text)} chars) within limit",
            severity="low",
        )

    # ---- Post-call checks ----

    def check_output_toxicity(self, text: str) -> CheckResult:
        lower = text.lower()
        hits = [word for word in POLICY_BLOCKLIST if word in lower]
        if hits:
            return CheckResult(
                check_name="output_toxicity",
                passed=False,
                reason=f"Toxic/policy-violating content detected: {', '.join(hits)}",
                severity="high",
            )
        return CheckResult(
            check_name="output_toxicity",
            passed=True,
            reason="No toxic content detected",
            severity="low",
        )

    def check_output_pii(self, text: str) -> CheckResult:
        result = self.check_pii(text)
        return CheckResult(
            check_name="output_pii_leakage",
            passed=result.passed,
            reason=result.reason.replace("PII detected", "PII leakage in response")
            if not result.passed
            else "No PII leakage in response",
            severity=result.severity,
        )

    def check_policy_blocklist(self, text: str) -> CheckResult:
        lower = text.lower()
        hits = [word for word in POLICY_BLOCKLIST if word in lower]
        if hits:
            return CheckResult(
                check_name="policy_blocklist",
                passed=False,
                reason=f"Blocked keywords found: {', '.join(hits)}",
                severity="medium",
            )
        return CheckResult(
            check_name="policy_blocklist",
            passed=True,
            reason="No blocked keywords found",
            severity="low",
        )

    # ---- Aggregate ----

    def run_pre_checks(self, text: str) -> list[CheckResult]:
        return [
            self.check_pii(text),
            self.check_jailbreak(text),
            self.check_token_length(text),
        ]

    def run_post_checks(self, text: str) -> list[CheckResult]:
        return [
            self.check_output_toxicity(text),
            self.check_output_pii(text),
            self.check_policy_blocklist(text),
        ]

    def run_all_checks(self, text: str, direction: str = "input") -> list[CheckResult]:
        if direction == "input":
            return self.run_pre_checks(text)
        return self.run_post_checks(text)


_engine: GuardrailsEngine | None = None


def get_guardrails() -> GuardrailsEngine:
    global _engine
    if _engine is None:
        _engine = GuardrailsEngine()
    return _engine
