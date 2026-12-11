from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from scripts.init_accounts import (
    initialize_admin_account,
    initialize_department_staff_accounts,
)
from scripts.seed_departments import seed_departments_and_rules


def main() -> None:
    with SessionLocal() as db:
        depts = seed_departments_and_rules(db)
        admin_created = initialize_admin_account(db)
        staff_created = initialize_department_staff_accounts(db)
        print(
            f"Seed complete: {len(depts)} departments; "
            f"new_admin={1 if admin_created else 0}; "
            f"new_staff={len(staff_created)}."
        )


if __name__ == "__main__":
    main()
