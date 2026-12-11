import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.integrations.llm import (
    BaseLLMProvider,
    LLMProviderUnavailableError,
    build_safe_fallback_result,
)
from app.models.chat import ChatMessage, ChatSession
from app.models.department import Department
from app.models.enums import MessageSenderType
from app.models.support_case import SupportCase
from app.models.triage import TriageAssessment
from app.models.user import User
from app.schemas.chat import (
    ChatMessageExchangeResponse,
    ChatMessageRead,
    ChatSessionCreate,
    ChatSessionDetail,
)
from app.schemas.triage import LLMAnalyzeInput, LLMContextMessage
from app.services.audit_service import record_audit_event
from app.services.triage_service import _to_assessment_read


def _get_owned_session(db: Session, student_id: uuid.UUID, session_id: uuid.UUID) -> ChatSession:
    session = db.scalar(
        select(ChatSession)
        .options(joinedload(ChatSession.messages))
        .where(ChatSession.id == session_id)
    )
    if not session:
        raise NotFoundError("Chat session not found.")
    if session.student_id != student_id:
        raise PermissionDeniedError("You can only access your own chat sessions.")
    return session


def create_chat_session(
    db: Session,
    *,
    student: User,
    payload: ChatSessionCreate,
) -> ChatSession:
    session = ChatSession(
        student_id=student.id,
        title=payload.title.strip() if payload.title else None,
        status="ACTIVE",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_student_sessions(db: Session, *, student_id: uuid.UUID) -> list[ChatSession]:
    stmt = (
        select(ChatSession)
        .where(ChatSession.student_id == student_id)
        .order_by(ChatSession.updated_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_student_session_detail(
    db: Session,
    *,
    student_id: uuid.UUID,
    session_id: uuid.UUID,
) -> ChatSessionDetail:
    session = _get_owned_session(db, student_id, session_id)
    case_refs = list(
        db.scalars(
            select(SupportCase.case_reference).where(
                SupportCase.chat_session_id == session.id,
                SupportCase.student_id == student_id,
            )
        ).all()
    )
    latest_assessment = db.scalar(
        select(TriageAssessment)
        .where(
            TriageAssessment.session_id == session.id,
            TriageAssessment.student_id == student_id,
        )
        .order_by(TriageAssessment.created_at.desc())
    )
    return ChatSessionDetail(
        id=session.id,
        student_id=session.student_id,
        title=session.title,
        status=session.status,
        latest_concern_summary=session.latest_concern_summary,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[ChatMessageRead.model_validate(m) for m in session.messages],
        linked_case_references=case_refs,
        latest_triage=_to_assessment_read(latest_assessment) if latest_assessment else None,
    )


def list_session_messages(
    db: Session,
    *,
    student_id: uuid.UUID,
    session_id: uuid.UUID,
) -> list[ChatMessage]:
    session = _get_owned_session(db, student_id, session_id)
    return list(session.messages)


def delete_chat_session(
    db: Session,
    *,
    student_id: uuid.UUID,
    session_id: uuid.UUID,
    ip_address: str | None = None,
) -> None:
    """
    Delete a chat session (and its messages/triage assessments) owned by the student.
    Any already-submitted SupportCases are preserved with chat_session_id/triage_assessment_id unlinked.
    """
    session = _get_owned_session(db, student_id, session_id)
    assessment_ids = list(
        db.scalars(
            select(TriageAssessment.id).where(TriageAssessment.session_id == session.id)
        ).all()
    )

    try:
        linked_cases = db.scalars(
            select(SupportCase).where(SupportCase.chat_session_id == session.id)
        ).all()
        for sc in linked_cases:
            sc.chat_session_id = None
            if sc.triage_assessment_id in assessment_ids:
                sc.triage_assessment_id = None

        if assessment_ids:
            triage_cases = db.scalars(
                select(SupportCase).where(
                    SupportCase.triage_assessment_id.in_(assessment_ids)
                )
            ).all()
            for sc in triage_cases:
                sc.triage_assessment_id = None

        db.flush()
        db.delete(session)
        record_audit_event(
            db,
            actor_user_id=student_id,
            action="CHAT_SESSION_DELETED",
            resource_type="chat_session",
            resource_id=str(session_id),
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise


def post_message_and_get_assistant_reply(
    db: Session,
    *,
    student_id: uuid.UUID,
    session_id: uuid.UUID,
    content: str,
    llm_provider: BaseLLMProvider,
) -> ChatMessageExchangeResponse:
    session = _get_owned_session(db, student_id, session_id)

    # Snapshot prior conversation before inserting the new message
    history = [
        LLMContextMessage(sender_type=m.sender_type.value, content=m.content)
        for m in session.messages[-10:]
    ]

    student_msg = ChatMessage(
        session_id=session.id,
        sender_type=MessageSenderType.STUDENT,
        content=content.strip(),
    )
    db.add(student_msg)
    db.flush()

    active_dept_codes = list(
        db.scalars(select(Department.code).where(Department.is_active.is_(True))).all()
    )

    llm_input = LLMAnalyzeInput(
        latest_message=student_msg.content,
        conversation_history=history,
        available_department_codes=active_dept_codes,
    )

    try:
        llm_result = llm_provider.analyze_concern(llm_input)
    except LLMProviderUnavailableError as exc:
        llm_result = build_safe_fallback_result(
            provider_name=llm_provider.provider_name,
            reason=str(exc),
        )

    assistant_msg = ChatMessage(
        session_id=session.id,
        sender_type=MessageSenderType.ASSISTANT,
        content=llm_result.structured.student_reply,
        metadata_json={
            "llm_provider": llm_result.provider_name,
            "is_mock": llm_result.is_mock,
            "is_fallback": llm_result.is_fallback,
            "concern_category": llm_result.structured.concern_category.value,
            "urgency": llm_result.structured.urgency.value,
            "suggested_department_code": llm_result.structured.suggested_department_code,
        },
    )
    db.add(assistant_msg)

    if not session.title:
        snippet = student_msg.content[:72]
        session.title = snippet + ("..." if len(student_msg.content) > 72 else "")
    session.latest_concern_summary = llm_result.structured.case_summary

    db.commit()
    db.refresh(student_msg)
    db.refresh(assistant_msg)

    return ChatMessageExchangeResponse(
        student_message=ChatMessageRead.model_validate(student_msg),
        assistant_message=ChatMessageRead.model_validate(assistant_msg),
        llm_provider=llm_result.provider_name,
        is_fallback=llm_result.is_fallback,
    )
