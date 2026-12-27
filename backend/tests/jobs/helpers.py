"""Shared setup of the reminder job tests."""

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.activity import ReminderType
from app.models.customer import Customer
from app.services import reminder_notifications as job
from tests.conftest import FakeMailServer
from tests.factories import make_customer, make_user

DUE = datetime(2026, 3, 10, 10, 0)
NOTIFY = datetime(2026, 3, 10, 9, 30)


def settings(**values: Any) -> Settings:
    data: dict[str, Any] = {
        "database_url": "mysql+pymysql://unused/unused",
        "secret_key": "unused",
        "reminders_enabled": True,
        "reminders_start_at": datetime(2026, 1, 1),
        "smtp_host": "smtp.example.com",
        "reminder_from_email": "crm@example.com",
    }
    data.update(values)
    return Settings(_env_file=None, **data)


def setup(db: Session) -> Customer:
    db.add(ReminderType(id=1, text="Call"))
    make_user(db, "anna")
    make_user(db, "luca")
    return make_customer(db, "Acme")


def run(
    db: Session,
    server: FakeMailServer,
    now: datetime = NOTIFY,
    *,
    dry_run: bool = False,
    config: Settings | None = None,
) -> job.Report:
    return job.run(db, config or settings(), now=now, connect=server.connect, dry_run=dry_run)
