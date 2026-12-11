from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import TokenContext, get_current_user, get_token_context
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    StudentRegisterRequest,
    TokenResponse,
    UserRead,
)
from app.schemas.common import MessageResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_student(
    payload: StudentRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> UserRead:
    """Register a new STUDENT account in Neon PostgreSQL with Argon2 password hashing."""
    ip_address = request.client.host if request.client else None
    return auth_service.register_student(db, payload, ip_address=ip_address)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a student or staff user via university ID or email and password."""
    ip_address = request.client.host if request.client else None
    return auth_service.authenticate_local_user(db, payload, ip_address=ip_address)


@router.get("/me", response_model=UserRead)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    """Return the currently authenticated user's profile and active department memberships."""
    return auth_service.build_user_read(db, current_user)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    ctx: TokenContext = Depends(get_token_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the current JWT access token."""
    ip_address = request.client.host if request.client else None
    auth_service.revoke_access_token(
        db,
        jti=ctx.jti,
        user_id=ctx.user.id,
        expires_at=ctx.expires_at,
        ip_address=ip_address,
    )
    return MessageResponse(message="Successfully logged out.")
