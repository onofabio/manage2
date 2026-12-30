"""Daily activity report (FR-100): text of the day and delivery.

The job writes nothing to the database: it does not record that the report was sent, so every
run sends it. Running it once a day is up to the systemd timer.
"""

import logging
import smtplib
from dataclasses import dataclass
from datetime import datetime

from pydantic.networks import validate_email
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.activity import Note, Reminder
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.contact import Contact
from app.models.csv_list import split_csv
from app.models.customer import Customer
from app.models.history import History
from app.models.proposal import Proposal
from app.repositories import daily_report as repo
from app.repositories import settings as settings_repo
from app.services import mail
from app.services.company_notes import HISTORY_NOTE_ADDED, HISTORY_NOTE_UPDATED
from app.services.company_reminders import HISTORY_REMINDER_ADDED, HISTORY_REMINDER_UPDATED
from app.services.settings import GENERAL, REPORT_RECIPIENTS

log = logging.getLogger("app.jobs.daily_report")

SUBJECT = "Activities daily report"
NO_ACTIVITIES = "NO ACTIVITIES TODAY"
# `history.user` defaults to this value in the legacy schema.
DEFAULT_USER = "manage"
_SEND_ERRORS = (smtplib.SMTPException, OSError)


@dataclass
class Report:
    sent: int = 0
    failed: int = 0
    preview: str = ""  # dry run
    exit_code: int = 0


def _company_name(db: Session, company_id: int | None) -> str:
    company = db.get(Customer, company_id) if company_id else None
    return (company.company or "") if company else ""


def _entity_name(db: Session, entity_type: str, entity_id: int) -> str:
    """Readable name of a record, empty when there is none."""
    if entity_type == ENTITY_CUSTOMER:
        return _company_name(db, entity_id)
    if entity_type == ENTITY_CONTACT:
        contact = db.get(Contact, entity_id)
        if contact is None:
            return ""
        name = " ".join(p for p in (contact.first_name, contact.last_name) if p)
        company = _company_name(db, contact.id_customer)
        return f"{name} ({company})" if name and company else name
    if entity_type == ENTITY_PROPOSAL:
        proposal = db.get(Proposal, entity_id)
        if proposal is None:
            return ""
        company = _company_name(db, proposal.id_customer)
        return f"{proposal.id} ({company})" if company else str(proposal.id)
    return ""


def _target_id(db: Session, item: History) -> int | None:
    """ "Added/Updated" notes and reminders store their own id, not the id of their record."""
    if item.message in (HISTORY_NOTE_ADDED, HISTORY_NOTE_UPDATED):
        note = db.get(Note, item.id_entity)
        return note.id_entity if note else None
    if item.message in (HISTORY_REMINDER_ADDED, HISTORY_REMINDER_UPDATED):
        reminder = db.get(Reminder, item.id_entity)
        return reminder.id_entity if reminder else None
    return item.id_entity


def _line(db: Session, item: History) -> str:
    name = ""
    try:
        target = _target_id(db, item)
        if target is not None:
            name = _entity_name(db, item.entity_type, target)
    except Exception as exc:  # one bad row must not stop the report
        log.warning("unreadable event=%s error=%s", item.id, type(exc).__name__)
    return mail.one_line(f"{item.message} on {item.entity_type} {name or item.id_entity}")


def build_body(db: Session, now: datetime) -> str:
    """Activities from midnight to `now`, one section per user."""
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    sections: dict[str, list[str]] = {}
    headings: dict[str, str] = {}
    for item in repo.events(db, start, now):
        user = mail.one_line(item.user or "") or DEFAULT_USER
        key = user.casefold()
        headings.setdefault(key, user)
        sections.setdefault(key, []).append(_line(db, item))
    if not sections:
        return NO_ACTIVITIES
    return "\n\n".join(
        "\n".join([f"User: {headings[key]}", *sections[key]]) for key in sorted(sections)
    )


def _recipients(db: Session) -> list[str]:
    return split_csv(settings_repo.category(db, GENERAL).get(REPORT_RECIPIENTS))


def _missing_configuration(settings: Settings, recipients: list[str]) -> list[str]:
    missing = []
    if not settings.daily_report_enabled:
        missing.append("DAILY_REPORT_ENABLED")
    if not settings.smtp_host:
        missing.append("SMTP_HOST")
    try:
        validate_email(settings.reminder_from_email)
    except ValueError:
        missing.append("REMINDER_FROM_EMAIL")
    if not recipients:
        missing.append(f"{REPORT_RECIPIENTS} (settings page)")
    return missing


def _deliver(
    settings: Settings, connect: mail.Connect, recipients: list[str], body: str, report: Report
) -> None:
    addresses = []
    for position, address in enumerate(recipients, start=1):
        try:
            validate_email(address)
        except ValueError:
            report.failed += 1
            log.error("failed recipient=%s error=invalid_email", position)
        else:
            addresses.append((position, address))
    if not addresses:
        return
    attempted = 0
    try:
        with connect() as sender:
            for position, address in addresses:
                attempted += 1
                try:
                    sender.send_message(mail.report_message(settings, address, SUBJECT, body))
                except _SEND_ERRORS as exc:
                    report.failed += 1
                    log.error("failed recipient=%s error=%s", position, type(exc).__name__)
                else:
                    report.sent += 1
    except _SEND_ERRORS as exc:
        log.error("mail server error=%s", type(exc).__name__)
        report.failed += len(addresses) - attempted


def run(
    db: Session,
    settings: Settings,
    *,
    now: datetime,
    connect: mail.Connect,
    dry_run: bool = False,
) -> Report:
    report = Report()
    recipients = _recipients(db)
    if dry_run:
        report.preview = f"To: {', '.join(recipients)}\nSubject: {SUBJECT}\n\n{build_body(db, now)}"
        return report
    if missing := _missing_configuration(settings, recipients):
        log.error("nothing sent, missing or invalid: %s", ", ".join(missing))
        report.exit_code = 2
        return report

    _deliver(settings, connect, recipients, build_body(db, now), report)
    if report.failed:
        report.exit_code = 1
    log.info("done sent=%s failed=%s", report.sent, report.failed)
    return report
