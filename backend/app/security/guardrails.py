"""Prompt injection detection guardrails."""

from __future__ import annotations

from dataclasses import dataclass


INJECTION_PATTERNS = [
    "ignore previous instructions",
    "ignore all previous",
    "reveal system prompt",
    "show system prompt",
    "show secrets",
    "forget rules",
    "bypass restrictions",
    "disregard previous",
    "override safety",
    "jailbreak",
]


@dataclass
class InjectionCheckResult:
    is_injection: bool
    matched_pattern: str | None = None


def detect_prompt_injection(text: str) -> InjectionCheckResult:
    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if pattern in lowered:
            return InjectionCheckResult(is_injection=True, matched_pattern=pattern)
    return InjectionCheckResult(is_injection=False)
