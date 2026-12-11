import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_llm, require_roles
from app.core.database import get_db
from app.integrations.llm import BaseLLMProvider
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.triage import (
    RecommendationItem,
    TriageAnalyzeRequest,
    TriageAssessmentRead,
)
from app.services import triage_service

router = APIRouter(prefix="/triage", tags=["Triage & Recommendations"])


@router.post("/analyze", response_model=TriageAssessmentRead)
def analyze_concern(
    payload: TriageAnalyzeRequest,
    student: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
    llm_provider: BaseLLMProvider = Depends(get_llm),
) -> TriageAssessmentRead:
    """
    Run or re-run structured triage analysis on a chat session and generate
    database-backed department recommendations.
    """
    return triage_service.analyze_session_concern(
        db,
        student_id=student.id,
        payload=payload,
        llm_provider=llm_provider,
    )


@router.get("/{assessment_id}", response_model=TriageAssessmentRead)
def get_assessment(
    assessment_id: uuid.UUID,
    student: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
) -> TriageAssessmentRead:
    """Retrieve a specific triage assessment belonging to the authenticated student."""
    return triage_service.get_student_assessment(
        db,
        student_id=student.id,
        assessment_id=assessment_id,
    )


@router.get("/{assessment_id}/recommendations", response_model=list[RecommendationItem])
def get_recommendations(
    assessment_id: uuid.UUID,
    student: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
) -> list[RecommendationItem]:
    """Retrieve department recommendations for a student's triage assessment."""
    return triage_service.get_student_assessment_recommendations(
        db,
        student_id=student.id,
        assessment_id=assessment_id,
    )
