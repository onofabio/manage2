"""Shared setup of the daily report job tests (FR-100)."""

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.contact import Contact
from app.models.history import History
from app.models.lookup import Setting
from app.services import daily_report as job
from tests.conftest import FakeMailServer
from tests.factories import make_customer
from tests.jobs.helpers import settings as mail_settings

NOW = datetime(2026, 3, 10, 19, 0)
MORNING = datetime(2026, 3, 10, 9, 0)


def settings(**values: Any) -> Settings:
    return mail_settings(**{"daily_report_enabled": True, **values})


def set_recipients(db: Session, value: str = "boss@example.com") -> None:
    db.add(Setting(name="DAILY_REPORT_RECIPIENTS", value=value, category="GENERAL"))
    db.flush()


def add_event(
    db: Session,
    message: str,
    entity_id: int,
    entity_type: str = "CUSTOMER",
    *,
    user: str = "mario",
    at: datetime = MORNING,
) -> None:
    db.add(
        History(
            history_datetime=at,
            id_entity=entity_id,
            entity_type=entity_type,
            user=user,
            message=message,
        )
    )
    db.flush()


def make_contact(db: Session, first: str, last: str, company: str | None = None) -> Contact:
    customer = make_customer(db, company) if company else None
    contact = Contact(
        first_name=first, last_name=last, id_customer=customer.id if customer else 0, key_contact=0
    )
    db.add(contact)
    db.flush()
    return contact


def run(
    db: Session,
    server: FakeMailServer,
    *,
    now: datetime = NOW,
    dry_run: bool = False,
    config: Settings | None = None,
) -> job.Report:
    return job.run(db, config or settings(), now=now, connect=server.connect, dry_run=dry_run)


def body(server: FakeMailServer) -> str:
    return str(server.sent[0].get_content())
