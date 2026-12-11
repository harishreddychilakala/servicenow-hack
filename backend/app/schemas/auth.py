from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.enums import UserRole
from app.schemas.common import ORMBase


class StudentRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    student_id: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    role: str | None = Field(
        default=None,
        description="Optional; if supplied, only STUDENT is permitted.",
    )

    @field_validator("role")
    @classmethod
    def forbid_privileged_role(cls, value: str | None) -> str | None:
        if value is not None and value.strip().upper() != UserRole.STUDENT.value:
            raise ValueError("Public registration only allows the STUDENT role.")
        return value

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "StudentRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password must match.")
        return self


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="University ID or email address",
    )
    password: str = Field(..., min_length=4, max_length=128)
    expected_role: UserRole | None = Field(
        default=None,
        description="Optional portal role enforcement (STUDENT, DEPARTMENT_STAFF, or ADMIN).",
    )


class UserDepartmentSummary(ORMBase):
    department_id: uuid.UUID
    department_code: str
    department_name: str
    title: str | None = None
    is_lead: bool = False


class UserRead(ORMBase):
    id: uuid.UUID
    university_id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    auth_provider: str
    last_login_at: datetime | None = None
    departments: list[UserDepartmentSummary] = Field(default_factory=list)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    auth_mode: str
    user: UserRead


class AdminUserCreate(BaseModel):
    university_id: str = Field(..., min_length=2, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole
    is_active: bool = True


class AdminStaffCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    login_id: str = Field(..., min_length=2, max_length=64)
    email: EmailStr
    department_code: str = Field(..., min_length=2, max_length=64)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    title: str | None = Field(default=None, max_length=120)
    is_lead: bool = False


class AdminStaffCreateResponse(BaseModel):
    user: UserRead
    generated_temporary_password: str | None = None


class UserActivationUpdate(BaseModel):
    is_active: bool
