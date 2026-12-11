from app.integrations.llm.base import BaseLLMProvider, LLMProviderResult
from app.models.enums import ConcernCategory, UrgencyLevel
from app.schemas.triage import LLMAnalyzeInput, LLMStructuredResponse


class MockLLMProvider(BaseLLMProvider):
    """
    Deterministic mock LLM provider for local backend development and testing.
    Explicitly marks responses with provider_name='mock' and is_mock=True so callers
    never confuse mock output with a live external LLM response.
    """

    provider_name = "mock"
    is_mock = True

    _CATEGORY_KEYWORDS: dict[ConcernCategory, tuple[str, ...]] = {
        ConcernCategory.MENTAL_HEALTH: (
            "anxious",
            "anxiety",
            "stress",
            "depress",
            "panic",
            "counsel",
            "mental",
            "overwhelm",
            "burnout",
            "sleep",
            "lonely",
            "crisis",
            "self-harm",
            "hopeless",
        ),
        ConcernCategory.ACADEMIC_SUPPORT: (
            "exam",
            "grade",
            "assignment",
            "course",
            "tutor",
            "study",
            "academic",
            "extension",
            "thesis",
            "professor",
            "probation",
            "failing",
            "deadline",
        ),
        ConcernCategory.FINANCIAL_AID: (
            "tuition",
            "fee",
            "scholarship",
            "bursary",
            "loan",
            "money",
            "financial",
            "afford",
            "rent",
            "grant",
            "stipend",
            "debt",
        ),
        ConcernCategory.ACCESSIBILITY: (
            "disability",
            "accessibility",
            "accommodation",
            "wheelchair",
            "adhd",
            "dyslexia",
            "screen reader",
            "hearing",
            "visual",
            "mobility",
            "extra time",
        ),
        ConcernCategory.STUDENT_WELFARE: (
            "housing",
            "hostel",
            "roommate",
            "harass",
            "safety",
            "visa",
            "food",
            "welfare",
            "emergency",
            "family",
            "bereavement",
        ),
    }

    _HIGH_URGENCY_KEYWORDS: tuple[str, ...] = (
        "urgent",
        "immediately",
        "crisis",
        "unsafe",
        "self-harm",
        "hopeless",
        "suicidal",
        "evict",
        "eviction",
        "panic attack",
        "emergency",
        "tomorrow",
        "today",
    )

    _MEDIUM_URGENCY_KEYWORDS: tuple[str, ...] = (
        "struggling",
        "worried",
        "anxious",
        "stress",
        "deadline",
        "overdue",
        "behind",
        "extension",
        "falling behind",
        "afford",
    )

    def analyze_concern(self, payload: LLMAnalyzeInput) -> LLMProviderResult:
        history_text = " ".join(m.content for m in payload.conversation_history[-6:]).lower()
        latest_text = payload.latest_message.lower()
        combined_text = f"{history_text} {latest_text}"

        # Score categories with higher weight on the latest student message
        scores: dict[ConcernCategory, int] = {}
        for category, keywords in self._CATEGORY_KEYWORDS.items():
            latest_hits = sum(2 for kw in keywords if kw in latest_text)
            history_hits = sum(1 for kw in keywords if kw in history_text)
            score = latest_hits + history_hits
            if score > 0:
                scores[category] = score

        if scores:
            concern_category = max(scores, key=lambda c: scores[c])
        else:
            concern_category = ConcernCategory.OTHER

        # Assess urgency without performing clinical diagnosis
        if any(kw in combined_text for kw in self._HIGH_URGENCY_KEYWORDS):
            urgency = UrgencyLevel.HIGH
        elif any(kw in combined_text for kw in self._MEDIUM_URGENCY_KEYWORDS):
            urgency = UrgencyLevel.MEDIUM
        else:
            urgency = UrgencyLevel.LOW

        dept_code = (
            concern_category.value
            if concern_category != ConcernCategory.OTHER
            else "STUDENT_WELFARE"
        )
        if (
            payload.available_department_codes
            and dept_code not in payload.available_department_codes
        ):
            dept_code = payload.available_department_codes[0]

        requires_human_review = urgency == UrgencyLevel.HIGH

        secondary_mentions = [
            cat.value for cat, cnt in scores.items() if cat != concern_category and cnt > 0
        ]
        summary_snippet = payload.latest_message.strip()
        if len(summary_snippet) > 220:
            summary_snippet = summary_snippet[:217] + "..."

        reply_parts = [
            "[Mock Development Provider] Thank you for sharing what you are going through.",
            (
                f"Based on your message, this appears related to {concern_category.value.replace('_', ' ').title()} "
                f"(urgency: {urgency.value})."
            ),
        ]
        if secondary_mentions:
            reply_parts.append(
                f"We also noted related aspects ({', '.join(secondary_mentions)}) that can be coordinated "
                "under one shared support case so you do not have to repeat your story."
            )
        if urgency == UrgencyLevel.HIGH:
            reply_parts.append(
                "Because this sounds time-sensitive, we recommend submitting a support request right away "
                "so a coordinator or advisor can prioritize human review."
            )
        else:
            reply_parts.append(
                "You can review the recommended support options below, update your details if needed, "
                "or confirm submission to create your centralized Support Case."
            )

        reason = (
            f"Mock triage matched primary concern category {concern_category.value} "
            f"with urgency {urgency.value}."
        )
        if secondary_mentions:
            reason += f" Secondary overlap detected: {', '.join(secondary_mentions)}."

        next_steps = self._default_next_steps(concern_category, urgency)

        structured = LLMStructuredResponse(
            student_reply=" ".join(reply_parts),
            concern_category=concern_category,
            urgency=urgency,
            suggested_department_code=dept_code,
            recommendation_reason=reason,
            case_summary=f"Student concern ({concern_category.value}): {summary_snippet}",
            requires_human_review=requires_human_review,
            recommended_next_steps=next_steps,
        )

        return LLMProviderResult(
            provider_name=self.provider_name,
            is_mock=True,
            is_fallback=False,
            structured=structured,
            raw_payload={
                "provider": "mock",
                "is_mock": True,
                "matched_scores": {k.value: v for k, v in scores.items()},
                "system_instructions_used": True,
            },
        )

    @staticmethod
    def _default_next_steps(category: ConcernCategory, urgency: UrgencyLevel) -> list[str]:
        steps_map: dict[ConcernCategory, list[str]] = {
            ConcernCategory.MENTAL_HEALTH: [
                "Review Mental Health & Counselling intake options",
                "Confirm submission to connect with a wellbeing advisor without repeating your story",
            ],
            ConcernCategory.ACADEMIC_SUPPORT: [
                "Confirm submission to request academic advising or extension guidance",
                "Prepare relevant course codes or upcoming assessment dates if applicable",
            ],
            ConcernCategory.FINANCIAL_AID: [
                "Review Financial Aid emergency fund and bursary eligibility",
                "Confirm submission to speak confidentially with a financial aid officer",
            ],
            ConcernCategory.STUDENT_WELFARE: [
                "Confirm submission to connect with Student Welfare support staff",
                "Indicate any immediate housing, safety, or practical needs",
            ],
            ConcernCategory.ACCESSIBILITY: [
                "Confirm submission to initiate an accessibility & inclusion review",
                "Share preferred learning or exam accommodation needs in your case",
            ],
            ConcernCategory.OTHER: [
                "Confirm submission for coordinator triage and routing",
                "Add any extra context that may help identify the right support team",
            ],
        }
        steps = list(steps_map[category])
        if urgency == UrgencyLevel.HIGH:
            steps.insert(0, "Request immediate coordinator/human review due to high urgency")
        return steps
