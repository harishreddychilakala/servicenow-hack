from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schemas.triage import LLMAnalyzeInput, LLMStructuredResponse


class LLMProviderUnavailableError(Exception):
    """Raised when an external LLM provider cannot be reached or returns invalid output."""


@dataclass(frozen=True)
class LLMProviderResult:
    provider_name: str
    is_mock: bool
    is_fallback: bool
    structured: LLMStructuredResponse
    raw_payload: dict | None = None


class BaseLLMProvider(ABC):
    """Abstract interface for external LLM triage providers."""

    provider_name: str = "base"
    is_mock: bool = False

    SYSTEM_INSTRUCTIONS: str = (
        "You are a university student support triage assistant. "
        "Do NOT diagnose medical or mental-health conditions. "
        "Classify the student's concern into one of the supported categories "
        "(MENTAL_HEALTH, ACADEMIC_SUPPORT, FINANCIAL_AID, STUDENT_WELFARE, ACCESSIBILITY, OTHER), "
        "assess urgency (LOW, MEDIUM, HIGH), suggest an appropriate department code, "
        "and return strictly structured JSON matching the response schema."
    )

    @abstractmethod
    def analyze_concern(self, payload: LLMAnalyzeInput) -> LLMProviderResult:
        """Send student message + conversation context to the LLM and return validated output."""
        raise NotImplementedError


def build_safe_fallback_result(
    provider_name: str,
    reason: str = "External LLM service is currently unavailable.",
) -> LLMProviderResult:
    """Return a safe, clearly identified fallback response when external LLM fails."""
    structured = LLMStructuredResponse(
        student_reply=(
            "Our automated triage assistant is temporarily unavailable, so we could not "
            "complete an automated assessment right now. You can retry shortly, or submit "
            "a support request directly for a university coordinator to review."
        ),
        concern_category="OTHER",
        urgency="MEDIUM",
        suggested_department_code="STUDENT_WELFARE",
        recommendation_reason=f"Fallback routing applied ({reason}). Flagged for human review.",
        case_summary="Automated triage unavailable; student request queued for manual coordinator review.",
        requires_human_review=True,
        recommended_next_steps=[
            "Retry analysis in a moment or confirm submission for coordinator review",
            "Contact Student Welfare if you need immediate practical assistance",
        ],
    )
    return LLMProviderResult(
        provider_name=provider_name,
        is_mock=False,
        is_fallback=True,
        structured=structured,
        raw_payload={"fallback_reason": reason},
    )
