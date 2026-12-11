"""Enforce three-role UserRole enum (ADMIN, STUDENT, DEPARTMENT_STAFF)

Revision ID: 2a91c4e8f002
Revises: 70cef82f6a4a
Create Date: 2026-12-11 01:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "2a91c4e8f002"
down_revision: Union[str, Sequence[str], None] = "70cef82f6a4a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    op.execute(
        sa.text(
            "UPDATE users SET role = 'DEPARTMENT_STAFF' WHERE role = 'COORDINATOR'"
        )
    )
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("ALTER TABLE users DROP CONSTRAINT IF EXISTS userrole"))
        op.create_check_constraint(
            "userrole",
            "users",
            "role IN ('ADMIN', 'STUDENT', 'DEPARTMENT_STAFF')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("ALTER TABLE users DROP CONSTRAINT IF EXISTS userrole"))
        op.create_check_constraint(
            "userrole",
            "users",
            "role IN ('STUDENT', 'DEPARTMENT_STAFF', 'COORDINATOR', 'ADMIN')",
        )
