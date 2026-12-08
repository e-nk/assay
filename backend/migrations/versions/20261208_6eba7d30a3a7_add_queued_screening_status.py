"""add queued screening status

Revision ID: 6eba7d30a3a7
Revises: 46e42bcb44bc
Create Date: 2026-12-08 18:20:53.428450

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "6eba7d30a3a7"
down_revision: str | Sequence[str] | None = "46e42bcb44bc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


NEW_CHECK = "status IN ('queued', 'running', 'completed', 'incomplete', 'failed')"
OLD_CHECK = "status IN ('running', 'completed', 'incomplete', 'failed')"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_screenings_screening_status"), "screenings", type_="check")
    op.create_check_constraint(op.f("ck_screenings_screening_status"), "screenings", NEW_CHECK)


def downgrade() -> None:
    op.execute("UPDATE screenings SET status = 'failed' WHERE status = 'queued'")
    op.drop_constraint(op.f("ck_screenings_screening_status"), "screenings", type_="check")
    op.create_check_constraint(op.f("ck_screenings_screening_status"), "screenings", OLD_CHECK)
