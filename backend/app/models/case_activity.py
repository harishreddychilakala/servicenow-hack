import uuid

from sqlalchemy import Enum, ForeignKey, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ActivityUpdateType, ActivityVisibility, CaseStatus
from app.models.mixins import TimestampMixin


class CaseActivity(Base, TimestampMixin):
    __tablename__ = "case_activities"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("support_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    staff_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    update_type: Mapped[ActivityUpdateType] = mapped_column(
        Enum(ActivityUpdateType, native_enum=False, length=32),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    visibility: Mapped[ActivityVisibility] = mapped_column(
        Enum(ActivityVisibility, native_enum=False, length=32),
        nullable=False,
        default=ActivityVisibility.SHARED_DEPARTMENTS,
        index=True,
    )
    previous_status: Mapped[CaseStatus | None] = mapped_column(
        Enum(CaseStatus, native_enum=False, length=32),
        nullable=True,
    )
    new_status: Mapped[CaseStatus | None] = mapped_column(
        Enum(CaseStatus, native_enum=False, length=32),
        nullable=True,
    )

    support_case = relationship("SupportCase", back_populates="activities")
    department = relationship("Department")
    staff_user = relationship("User")
