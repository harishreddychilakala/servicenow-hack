import logging
from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog

logger = logging.getLogger("app.audit")


def record_audit_event(
    db: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    status: str = "SUCCESS",
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """
    Persist an audit event without logging sensitive student concerns or credentials.
    Caller controls transaction commit when invoked inside a business transaction.
    """
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        status=status,
        ip_address=ip_address,
        details=details,
    )
    db.add(entry)
    logger.info(
        "audit action=%s resource=%s:%s actor=%s status=%s",
        action,
        resource_type,
        resource_id or "-",
        str(actor_user_id) if actor_user_id else "anonymous",
        status,
    )
    return entry
