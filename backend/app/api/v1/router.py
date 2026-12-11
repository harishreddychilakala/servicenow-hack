from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    chat,
    department_cases,
    notifications,
    student_cases,
    triage,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(chat.router)
api_router.include_router(triage.router)
api_router.include_router(student_cases.router)
api_router.include_router(department_cases.router)
api_router.include_router(admin.router)
api_router.include_router(notifications.router)
