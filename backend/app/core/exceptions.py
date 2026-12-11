from fastapi import HTTPException, status


class AppError(HTTPException):
    """Base structured application HTTP exception."""

    def __init__(self, status_code: int, detail: str, code: str = "APP_ERROR") -> None:
        super().__init__(status_code=status_code, detail=detail)
        self.code = code


class AuthenticationError(AppError):
    def __init__(self, detail: str = "Invalid credentials or authentication failed.") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            code="AUTHENTICATION_ERROR",
        )


class PermissionDeniedError(AppError):
    def __init__(self, detail: str = "You do not have permission to perform this action.") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            code="PERMISSION_DENIED",
        )


class NotFoundError(AppError):
    def __init__(self, detail: str = "Requested resource was not found.") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            code="NOT_FOUND",
        )


class ConflictError(AppError):
    def __init__(self, detail: str = "Resource conflict occurred.") -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
            code="CONFLICT",
        )


class ValidationAppError(AppError):
    def __init__(self, detail: str = "Invalid request payload.") -> None:
        super().__init__(
            status_code=422,
            detail=detail,
            code="VALIDATION_ERROR",
        )
