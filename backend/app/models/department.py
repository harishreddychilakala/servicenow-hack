import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ConcernCategory, UrgencyLevel
from app.models.mixins import TimestampMixin


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    eligibility_info: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_waiting_time: Mapped[str] = mapped_column(String(120), nullable=False)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    memberships = relationship(
        "DepartmentMembership",
        back_populates="department",
        cascade="all, delete-orphan",
    )
    services = relationship(
        "DepartmentService",
        back_populates="department",
        cascade="all, delete-orphan",
    )
    routing_rules = relationship(
        "RoutingRule",
        back_populates="target_department",
        cascade="all, delete-orphan",
    )


class DepartmentMembership(Base, TimestampMixin):
    __tablename__ = "department_memberships"
    __table_args__ = (
        UniqueConstraint("department_id", "user_id", name="uq_department_user"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_lead: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    department = relationship("Department", back_populates="memberships")
    user = relationship("User", back_populates="department_memberships")


class DepartmentService(Base, TimestampMixin):
    __tablename__ = "department_services"
    __table_args__ = (
        UniqueConstraint("department_id", "name", name="uq_department_service_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_waiting_time: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    department = relationship("Department", back_populates="services")


class RoutingRule(Base, TimestampMixin):
    __tablename__ = "routing_rules"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    concern_category: Mapped[ConcernCategory] = mapped_column(
        Enum(ConcernCategory, native_enum=False, length=64),
        nullable=False,
        index=True,
    )
    min_urgency: Mapped[UrgencyLevel] = mapped_column(
        Enum(UrgencyLevel, native_enum=False, length=32),
        nullable=False,
        default=UrgencyLevel.LOW,
    )
    target_department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    secondary_department_codes: Mapped[list[Any]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    force_human_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    escalate_to_urgency: Mapped[UrgencyLevel | None] = mapped_column(
        Enum(UrgencyLevel, native_enum=False, length=32),
        nullable=True,
    )
    keywords: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    target_department = relationship("Department", back_populates="routing_rules")
