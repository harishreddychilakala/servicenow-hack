from datetime import datetime
import uuid

from pydantic import BaseModel, Field, field_validator

from app.models.enums import ConcernCategory, UrgencyLevel
from app.schemas.common import ORMBase


class LLMContextMessage(BaseModel):
    sender_type: str
    content: str


class LLMAnalyzeInput(BaseModel):
    latest_message: str
    conversation_history: list[LLMContextMessage] = Field(default_factory=list)
    available_department_codes: list[str] = Field(default_factory=list)


class LLMStructuredResponse(BaseModel):
    """Contract returned by any external LLM provider implementation."""

    student_reply: str = Field(..., min_length=1)
    concern_category: ConcernCategory = ConcernCategory.OTHER
    urgency: UrgencyLevel = UrgencyLevel.LOW
    suggested_department_code: str = Field(..., min_length=2, max_length=64)
    recommendation_reason: str = Field(..., min_length=1)
    case_summary: str = Field(..., min_length=1)
    requires_human_review: bool = False
    recommended_next_steps: list[str] = Field(default_factory=list)

    @field_validator("suggested_department_code")
    @classmethod
    def normalize_dept_code(cls, value: str) -> str:
        return value.strip().upper()


class RecommendationItem(BaseModel):
    department_id: uuid.UUID
    department_code: str
    department_name: str
    service_name: str
    recommendation_reason: str
    eligibility_info: str
    estimated_waiting_time: str
    next_steps: list[str] = Field(default_factory=list)
    is_primary: bool = True


class TriageAnalyzeRequest(BaseModel):
    session_id: uuid.UUID
    concern_text: str | None = Field(
        default=None,
        min_length=1,
        max_length=5000,
        description="Optional updated concern text. If omitted, uses latest student message in the session.",
    )


class TriageAssessmentRead(ORMBase):
    id: uuid.UUID
    session_id: uuid.UUID
    student_id: uuid.UUID
    concern_text: str
    llm_provider: str
    is_fallback: bool
    student_reply: str
    concern_category: ConcernCategory
    urgency: UrgencyLevel
    suggested_department_id: uuid.UUID | None = None
    suggested_department_code: str
    recommendation_reason: str
    case_summary: str
    requires_human_review: bool
    recommended_next_steps: list[str] = Field(default_factory=list)
    recommendations: list[RecommendationItem] = Field(default_factory=list)
    created_at: datetime
