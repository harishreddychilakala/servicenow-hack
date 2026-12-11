import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ConcernCategory, UrgencyLevel
from app.schemas.common import ORMBase


class DepartmentServiceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=2)
    eligibility_info: str | None = None
    estimated_waiting_time: str | None = Field(default=None, max_length=120)
    is_active: bool = True


class DepartmentServiceRead(ORMBase):
    id: uuid.UUID
    department_id: uuid.UUID
    name: str
    description: str
    eligibility_info: str | None = None
    estimated_waiting_time: str | None = None
    is_active: bool


class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Z0-9_]+$")
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=5)
    is_active: bool = True
    eligibility_info: str = Field(..., min_length=2)
    estimated_waiting_time: str = Field(..., min_length=2, max_length=120)
    contact_email: str | None = None
    services: list[DepartmentServiceCreate] = Field(default_factory=list)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, min_length=5)
    is_active: bool | None = None
    eligibility_info: str | None = None
    estimated_waiting_time: str | None = Field(default=None, max_length=120)
    contact_email: str | None = None


class DepartmentRead(ORMBase):
    id: uuid.UUID
    code: str
    name: str
    description: str
    is_active: bool
    eligibility_info: str
    estimated_waiting_time: str
    contact_email: str | None = None
    services: list[DepartmentServiceRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DepartmentMembershipCreate(BaseModel):
    user_id: uuid.UUID
    title: str | None = Field(default=None, max_length=120)
    is_lead: bool = False
    is_active: bool = True


class DepartmentMembershipRead(ORMBase):
    id: uuid.UUID
    department_id: uuid.UUID
    user_id: uuid.UUID
    title: str | None = None
    is_lead: bool
    is_active: bool
    created_at: datetime


class RoutingRuleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    concern_category: ConcernCategory
    min_urgency: UrgencyLevel = UrgencyLevel.LOW
    target_department_code: str = Field(..., min_length=2, max_length=64)
    secondary_department_codes: list[str] = Field(default_factory=list)
    priority: int = Field(default=100, ge=1, le=10000)
    force_human_review: bool = False
    escalate_to_urgency: UrgencyLevel | None = None
    keywords: list[str] = Field(default_factory=list)
    is_active: bool = True


class RoutingRuleRead(ORMBase):
    id: uuid.UUID
    name: str
    concern_category: ConcernCategory
    min_urgency: UrgencyLevel
    target_department_id: uuid.UUID
    secondary_department_codes: list[str] = Field(default_factory=list)
    priority: int
    force_human_review: bool
    escalate_to_urgency: UrgencyLevel | None = None
    keywords: list[str] = Field(default_factory=list)
    is_active: bool
    created_at: datetime
    updated_at: datetime
