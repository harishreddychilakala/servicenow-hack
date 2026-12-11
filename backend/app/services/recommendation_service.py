from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.department import Department
from app.schemas.triage import RecommendationItem


def build_recommendations(
    db: Session,
    *,
    primary_department: Department,
    secondary_department_codes: list[str],
    recommendation_reason: str,
    next_steps: list[str],
) -> list[RecommendationItem]:
    """
    Build structured support recommendations from database department records,
    available services, eligibility rules, and current estimated waiting times.
    """
    recommendations: list[RecommendationItem] = []

    def _add_dept_recommendations(dept: Department, is_primary: bool, reason: str) -> None:
        active_services = [svc for svc in dept.services if svc.is_active]
        if active_services:
            svc = active_services[0]
            service_name = svc.name
            eligibility = svc.eligibility_info or dept.eligibility_info
            waiting_time = svc.estimated_waiting_time or dept.estimated_waiting_time
        else:
            service_name = f"{dept.name} General Intake"
            eligibility = dept.eligibility_info
            waiting_time = dept.estimated_waiting_time

        recommendations.append(
            RecommendationItem(
                department_id=dept.id,
                department_code=dept.code,
                department_name=dept.name,
                service_name=service_name,
                recommendation_reason=reason,
                eligibility_info=eligibility,
                estimated_waiting_time=waiting_time,
                next_steps=list(next_steps),
                is_primary=is_primary,
            )
        )

    _add_dept_recommendations(primary_department, is_primary=True, reason=recommendation_reason)

    seen_codes = {primary_department.code}
    cleaned_secondary = [
        code.strip().upper()
        for code in secondary_department_codes
        if code and code.strip().upper() not in seen_codes
    ]
    if cleaned_secondary:
        secondary_depts = db.scalars(
            select(Department)
            .options(joinedload(Department.services))
            .where(
                Department.code.in_(cleaned_secondary),
                Department.is_active.is_(True),
            )
        ).unique().all()

        for dept in secondary_depts:
            if dept.code in seen_codes:
                continue
            seen_codes.add(dept.code)
            _add_dept_recommendations(
                dept,
                is_primary=False,
                reason=(
                    f"Coordinated secondary support option from {dept.name} "
                    "linked under the same centralized case."
                ),
            )

    return recommendations
