from pathlib import Path
import sys

# Ensure backend/ is importable when executed as a standalone script
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.department import Department, DepartmentService, RoutingRule
from app.models.enums import ConcernCategory, UrgencyLevel

DEFAULT_DEPARTMENTS = [
    {
        "code": "MENTAL_HEALTH",
        "name": "Mental Health & Counselling",
        "description": "Confidential emotional wellbeing support, stress management, and counselling intake.",
        "eligibility_info": "All currently enrolled full-time and part-time university students.",
        "estimated_waiting_time": "1-2 business days (same-day triage for urgent concerns)",
        "contact_email": "counselling@university.example.edu",
        "services": [
            {
                "name": "Wellbeing Intake & Short-Term Counselling",
                "description": "Confidential 1-to-1 intake with a qualified student counsellor.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "1-2 business days",
            },
            {
                "name": "Urgent Wellbeing Escalation",
                "description": "Priority human review for high-distress or time-sensitive wellbeing situations.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "Within 4 hours during campus hours",
            },
        ],
    },
    {
        "code": "ACADEMIC_SUPPORT",
        "name": "Academic Support",
        "description": "Academic advising, assessment extension guidance, study skills, and progression support.",
        "eligibility_info": "All undergraduate and postgraduate students.",
        "estimated_waiting_time": "1-3 business days",
        "contact_email": "academic.support@university.example.edu",
        "services": [
            {
                "name": "Academic Advising & Extenuating Circumstances",
                "description": "Guidance on coursework extensions, deferred assessments, and study plans.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "1-2 business days",
            },
            {
                "name": "Peer Tutoring & Study Skills Coaching",
                "description": "Targeted tutoring and academic writing workshops.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "2-3 business days",
            },
        ],
    },
    {
        "code": "FINANCIAL_AID",
        "name": "Financial Aid & Assistance",
        "description": "Emergency bursaries, tuition payment plans, scholarships, and cost-of-living guidance.",
        "eligibility_info": "Enrolled students experiencing financial hardship or tuition questions.",
        "estimated_waiting_time": "2-3 business days",
        "contact_email": "financial.aid@university.example.edu",
        "services": [
            {
                "name": "Emergency Hardship Grant Assessment",
                "description": "Rapid financial review for rent, food, or urgent living expenses.",
                "eligibility_info": "Enrolled students facing unexpected financial hardship.",
                "estimated_waiting_time": "1-2 business days",
            },
            {
                "name": "Tuition & Fee Payment Plan Advising",
                "description": "Flexible installment scheduling and scholarship guidance.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "2-3 business days",
            },
        ],
    },
    {
        "code": "STUDENT_WELFARE",
        "name": "Student Welfare & Personal Support",
        "description": "Practical student support covering housing, personal safety, visas, and general welfare.",
        "eligibility_info": "All university students, including international and residential students.",
        "estimated_waiting_time": "1-2 business days",
        "contact_email": "welfare@university.example.edu",
        "services": [
            {
                "name": "Student Welfare Case Coordination",
                "description": "Holistic personal, housing, and campus life support.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "1 business day",
            },
            {
                "name": "Accommodation & Safety Support",
                "description": "Assistance with urgent housing disputes or personal safety concerns.",
                "eligibility_info": "All enrolled students.",
                "estimated_waiting_time": "Same day for urgent safety/housing cases",
            },
        ],
    },
    {
        "code": "ACCESSIBILITY",
        "name": "Accessibility & Inclusion",
        "description": "Reasonable academic adjustments, assistive technology, and inclusive learning plans.",
        "eligibility_info": "Students with disabilities, chronic health conditions, or neurodivergent learning needs.",
        "estimated_waiting_time": "2-4 business days",
        "contact_email": "accessibility@university.example.edu",
        "services": [
            {
                "name": "Individual Learning & Exam Adjustments",
                "description": "Setup of exam extra time, alternative formats, and classroom accommodations.",
                "eligibility_info": "Students requesting disability or health-related adjustments.",
                "estimated_waiting_time": "2-4 business days",
            },
            {
                "name": "Assistive Technology Consultation",
                "description": "Access to screen readers, captioning, and adaptive study tools.",
                "eligibility_info": "All eligible students.",
                "estimated_waiting_time": "2-3 business days",
            },
        ],
    },
]

DEFAULT_ROUTING_RULES = [
    {
        "name": "High Urgency Mental Health Escalation",
        "concern_category": ConcernCategory.MENTAL_HEALTH,
        "min_urgency": UrgencyLevel.HIGH,
        "target_code": "MENTAL_HEALTH",
        "secondary_codes": ["STUDENT_WELFARE"],
        "priority": 10,
        "force_human_review": True,
        "escalate_to_urgency": UrgencyLevel.HIGH,
        "keywords": [],
    },
    {
        "name": "Standard Mental Health Routing",
        "concern_category": ConcernCategory.MENTAL_HEALTH,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "MENTAL_HEALTH",
        "secondary_codes": [],
        "priority": 50,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
    {
        "name": "Standard Academic Support Routing",
        "concern_category": ConcernCategory.ACADEMIC_SUPPORT,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "ACADEMIC_SUPPORT",
        "secondary_codes": [],
        "priority": 50,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
    {
        "name": "Standard Financial Aid Routing",
        "concern_category": ConcernCategory.FINANCIAL_AID,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "FINANCIAL_AID",
        "secondary_codes": [],
        "priority": 50,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
    {
        "name": "Standard Student Welfare Routing",
        "concern_category": ConcernCategory.STUDENT_WELFARE,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "STUDENT_WELFARE",
        "secondary_codes": [],
        "priority": 50,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
    {
        "name": "Standard Accessibility Routing",
        "concern_category": ConcernCategory.ACCESSIBILITY,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "ACCESSIBILITY",
        "secondary_codes": ["ACADEMIC_SUPPORT"],
        "priority": 50,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
    {
        "name": "General Fallback Welfare Routing",
        "concern_category": ConcernCategory.OTHER,
        "min_urgency": UrgencyLevel.LOW,
        "target_code": "STUDENT_WELFARE",
        "secondary_codes": [],
        "priority": 90,
        "force_human_review": False,
        "escalate_to_urgency": None,
        "keywords": [],
    },
]


def seed_departments_and_rules(db: Session) -> dict[str, Department]:
    """Idempotently seed the 5 configurable departments, services, and routing rules."""
    dept_map: dict[str, Department] = {}

    for item in DEFAULT_DEPARTMENTS:
        dept = db.scalar(select(Department).where(Department.code == item["code"]))
        if not dept:
            dept = Department(
                code=item["code"],
                name=item["name"],
                description=item["description"],
                is_active=True,
                eligibility_info=item["eligibility_info"],
                estimated_waiting_time=item["estimated_waiting_time"],
                contact_email=item["contact_email"],
            )
            db.add(dept)
            db.flush()

        for svc_data in item["services"]:
            existing_svc = db.scalar(
                select(DepartmentService).where(
                    DepartmentService.department_id == dept.id,
                    DepartmentService.name == svc_data["name"],
                )
            )
            if not existing_svc:
                db.add(
                    DepartmentService(
                        department_id=dept.id,
                        name=svc_data["name"],
                        description=svc_data["description"],
                        eligibility_info=svc_data["eligibility_info"],
                        estimated_waiting_time=svc_data["estimated_waiting_time"],
                        is_active=True,
                    )
                )
        dept_map[dept.code] = dept

    db.flush()

    for rule_data in DEFAULT_ROUTING_RULES:
        existing_rule = db.scalar(
            select(RoutingRule).where(RoutingRule.name == rule_data["name"])
        )
        if not existing_rule:
            target_dept = dept_map[rule_data["target_code"]]
            db.add(
                RoutingRule(
                    name=rule_data["name"],
                    concern_category=rule_data["concern_category"],
                    min_urgency=rule_data["min_urgency"],
                    target_department_id=target_dept.id,
                    secondary_department_codes=rule_data["secondary_codes"],
                    priority=rule_data["priority"],
                    force_human_review=rule_data["force_human_review"],
                    escalate_to_urgency=rule_data["escalate_to_urgency"],
                    keywords=rule_data["keywords"],
                    is_active=True,
                )
            )

    db.commit()
    return dept_map


if __name__ == "__main__":
    with SessionLocal() as session:
        departments = seed_departments_and_rules(session)
        print(f"Seeded {len(departments)} departments and default routing rules.")
