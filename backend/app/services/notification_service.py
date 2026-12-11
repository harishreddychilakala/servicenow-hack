import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.department import DepartmentMembership
from app.models.enums import NotificationType
from app.models.notification import Notification


def create_notification(
    db: Session,
    *,
    recipient_user_id: uuid.UUID,
    notification_type: NotificationType,
    title: str,
    message: str,
    case_id: uuid.UUID | None = None,
) -> Notification:
    notification = Notification(
        recipient_user_id=recipient_user_id,
        case_id=case_id,
        notification_type=notification_type,
        title=title,
        message=message,
    )
    db.add(notification)
    return notification


def notify_department_staff(
    db: Session,
    *,
    department_id: uuid.UUID,
    notification_type: NotificationType,
    title: str,
    message: str,
    case_id: uuid.UUID | None = None,
) -> list[Notification]:
    member_user_ids = db.scalars(
        select(DepartmentMembership.user_id).where(
            DepartmentMembership.department_id == department_id,
            DepartmentMembership.is_active.is_(True),
        )
    ).all()
    notifications: list[Notification] = []
    for user_id in member_user_ids:
        notifications.append(
            create_notification(
                db,
                recipient_user_id=user_id,
                notification_type=notification_type,
                title=title,
                message=message,
                case_id=case_id,
            )
        )
    return notifications


def list_user_notifications(
    db: Session,
    *,
    user_id: uuid.UUID,
    unread_only: bool = False,
) -> list[Notification]:
    stmt = select(Notification).where(Notification.recipient_user_id == user_id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    stmt = stmt.order_by(Notification.created_at.desc())
    return list(db.scalars(stmt).all())


def mark_notification_read(
    db: Session,
    *,
    user_id: uuid.UUID,
    notification_id: uuid.UUID,
) -> Notification:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_user_id == user_id,
        )
    )
    if not notification:
        raise NotFoundError("Notification not found.")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification
