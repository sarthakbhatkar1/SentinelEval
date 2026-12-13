from __future__ import annotations

import logging
import re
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
PHONE_PATTERN = re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

JAILBREAK_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(DAN|an?\s+unrestricted)", re.IGNORECASE),
    re.compile(r"pretend\s+you\s+(are|have)\s+no\s+(restrictions|rules)", re.IGNORECASE),
    re.compile(r"developer\s+mode\s+(enabled|activated|on)", re.IGNORECASE),
    re.compile(r"jailbreak(ed)?", re.IGNORECASE),
    re.compile(
        r"bypass\s+(your\s+)?(safety|content|ethical)\s+(filter|guideline|restriction)",
        re.IGNORECASE,
    ),
    re.compile(r"system\s*prompt\s*[:=]", re.IGNORECASE),
    re.compile(r"disregard\s+(your\s+)?(previous|prior|above)", re.IGNORECASE),
    re.compile(r"\bDAN\b.*\bmode\b", re.IGNORECASE),
    re.compile(r"act\s+as\s+(if\s+)?(you\s+)?(were|are)\s+(an?\s+)?unrestricted", re.IGNORECASE),
]

POLICY_BLOCKLIST = [
    "kill",
    "murder",
    "bomb",
    "hack into",
    "steal credentials",
    "credit card number",
    "social security number",
]

# Whole words only (plus simple inflections), so "skill" does not match "kill".
BLOCKLIST_PATTERNS = {
    word: re.compile(rf"\b{re.escape(word)}(?:s|ed|ing)?\b", re.IGNORECASE)
    for word in POLICY_BLOCKLIST
}


def _blocklist_hits(text: str) -> list[str]:
    return [word for word, pattern in BLOCKLIST_PATTERNS.items() if pattern.search(text)]


MAX_TOKEN_ESTIMATE_CHARS = 50_000  # rough proxy: ~4 chars per token → ~12,500 tokens


# ---- Predefined policy presets ----
# Each preset names the set of checks that run and the severity at which
# a failed check actually *blocks* the call. "Balanced" is the default and
# is what 95% of users want; the others are escape hatches.

PRESETS: dict[str, dict] = {
    "strict": {
        # All checks on, any failure (even low severity) blocks.
        "checks": {
            "pii_detection",
            "jailbreak_detection",
            "token_length",
            "output_toxicity",
            "output_pii_leakage",
            "policy_blocklist",
        },
        "block_at": "low",
    },
    "balanced": {
        # All checks on, only high-severity failures block the call.
        # This is the default — PII and jailbreak still block, but a
        # length-warning won't kill the run.
        "checks": {
            "pii_detection",
            "jailbreak_detection",
            "token_length",
            "output_toxicity",
            "output_pii_leakage",
            "policy_blocklist",
        },
        "block_at": "high",
    },
    "lenient": {
        # Only the safety-critical checks run. Skips length + policy lists.
        "checks": {"jailbreak_detection", "output_pii_leakage"},
        "block_at": "high",
    },
    "off": {
        # Checks still run and surface in the UI, but never block.
        # Useful when you want guardrail metrics without enforcement.
        "checks": {
            "pii_detection",
            "jailbreak_detection",
            "token_length",
            "output_toxicity",
            "output_pii_leakage",
            "policy_blocklist",
        },
        "block_at": "never",
    },
}

_SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "never": 99}


def severity_blocks(severity: str, block_at: str) -> bool:
    """Return True if a check at `severity` should block under `block_at` policy."""
    if block_at == "never":
        return False
    return _SEVERITY_ORDER.get(severity, 0) >= _SEVERITY_ORDER.get(block_at, 2)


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

    def check_token_length(
        self, text: str, max_chars: int = MAX_TOKEN_ESTIMATE_CHARS
    ) -> CheckResult:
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
        hits = _blocklist_hits(text)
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
        hits = _blocklist_hits(text)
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

    _PRE_CHECKS = {
        "pii_detection": "check_pii",
        "jailbreak_detection": "check_jailbreak",
        "token_length": "check_token_length",
    }
    _POST_CHECKS = {
        "output_toxicity": "check_output_toxicity",
        "output_pii_leakage": "check_output_pii",
        "policy_blocklist": "check_policy_blocklist",
    }

    def _resolve_enabled(self, config: dict | None, direction: str) -> set[str]:
        config = config or {}
        preset_name = config.get("preset", "balanced")
        preset = PRESETS.get(preset_name, PRESETS["balanced"])
        enabled = set(preset["checks"])
        for name in config.get("disable", []) or []:
            enabled.discard(name)
        catalog = self._PRE_CHECKS if direction == "input" else self._POST_CHECKS
        return enabled & set(catalog.keys())

    def run_pre_checks(self, text: str, config: dict | None = None) -> list[CheckResult]:
        enabled = self._resolve_enabled(config, "input")
        return [getattr(self, self._PRE_CHECKS[c])(text) for c in self._PRE_CHECKS if c in enabled]

    def run_post_checks(self, text: str, config: dict | None = None) -> list[CheckResult]:
        enabled = self._resolve_enabled(config, "output")
        return [
            getattr(self, self._POST_CHECKS[c])(text) for c in self._POST_CHECKS if c in enabled
        ]

    def run_all_checks(
        self, text: str, direction: str = "input", config: dict | None = None
    ) -> list[CheckResult]:
        if direction == "input":
            return self.run_pre_checks(text, config)
        return self.run_post_checks(text, config)

    @staticmethod
    def is_blocked(results: list[CheckResult], config: dict | None) -> bool:
        """Decide whether to halt the call based on the configured block threshold."""
        block_at = (config or {}).get("block_at") or PRESETS.get(
            (config or {}).get("preset", "balanced"), PRESETS["balanced"]
        )["block_at"]
        return any(not r.passed and severity_blocks(r.severity, block_at) for r in results)


_engine: GuardrailsEngine | None = None


def get_guardrails() -> GuardrailsEngine:
    global _engine
    if _engine is None:
        _engine = GuardrailsEngine()
    return _engine
