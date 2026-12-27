"""reminders.notifiedAt: when the notification email was sent (FR-63, MIG-06)

Additive and nullable, so the legacy application keeps working on the same table. Existing rows
are not rewritten. Run it before updating the backend.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("reminders", sa.Column("notifiedAt", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("reminders", "notifiedAt")
