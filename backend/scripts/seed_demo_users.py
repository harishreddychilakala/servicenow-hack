"""
Account seeding entrypoint.
Delegates to scripts/init_accounts.py so zero hardcoded passwords exist in source code.
"""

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


def seed_initial_accounts() -> None:
    with SessionLocal() as db:
        admin_creds = initialize_admin_account(db)
        if admin_creds:
            print(f"Initialized Admin account: {admin_creds[0]}")
        staff_creds = initialize_department_staff_accounts(db)
        if staff_creds:
            print(f"Initialized {len(staff_creds)} Department Staff account(s).")


if __name__ == "__main__":
    seed_initial_accounts()
