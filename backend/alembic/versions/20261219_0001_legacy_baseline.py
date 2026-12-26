"""legacy baseline: the schema of the crm-php database, unchanged

On the existing production database do NOT run this migration: mark it as applied with
    uv run alembic stamp 0001
On an empty database (development, tests) it creates the legacy tables from
alembic/legacy_schema.sql (schema only, no data).

Revision ID: 0001
Revises:
Create Date: 2026-12-19
"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "legacy_schema.sql"


def _statements() -> list[str]:
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    return [s.strip() for s in sql.split(";\n") if s.strip()]


def upgrade() -> None:
    op.execute("SET FOREIGN_KEY_CHECKS=0")
    for statement in _statements():
        op.execute(statement)
    op.execute("SET FOREIGN_KEY_CHECKS=1")


def downgrade() -> None:
    names = [s.split("`")[1] for s in _statements() if s.upper().startswith("CREATE TABLE")]
    op.execute("SET FOREIGN_KEY_CHECKS=0")
    for name in names:
        op.execute(f"DROP TABLE IF EXISTS `{name}`")
    op.execute("SET FOREIGN_KEY_CHECKS=1")
