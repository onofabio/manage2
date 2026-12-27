"""Reminder emails (FR-63): which reminders are due, to whom, and the delivery.

`reminders.notifiedAt` is written and committed BEFORE sending, so two runs never send the same
email; it goes back to its previous value only if nobody received it. It is a technical state:
no history event (constitution V). The log never holds passwords, addresses or reminder texts.
"""

import logging
import smtplib
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from pydantic.networks import validate_email
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.activity import Reminder
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.csv_list import split_csv
from app.repositories import reminder_notifications as repo
from app.services import mail
from app.services.company_reminders import strip_suffix

log = logging.getLogger(__name__)

RETRY_WINDOW = timedelta(hours=24)
RUN_EVERY = timedelta(minutes=1)
# Italian labels of the legacy reminder types, as in the interface.
TYPE_LABELS = {
    "Call": "Telefonata",
    "Meeting": "Incontro",
    "Email": "Email",
    "Offer": "Offerta",
    "Other": "Altro",
}
_SEND_ERRORS = (smtplib.SMTPException, OSError)


@dataclass
class Report:
    sent: int = 0
    failed: int = 0
    skipped: int = 0
    abandoned: int = 0
    planned: list[tuple[int, str]] = field(default_factory=list)  # dry run
    exit_code: int = 0


@dataclass(frozen=True)
class _Due:
    """Values of a due reminder, detached from the session: the job commits between sends."""

    id: int
    due: datetime
    alert: int
    moment: datetime
    limit: datetime  # no retry after this
    previous: datetime | None
    entity: str
    type_label: str
    text: str
    recipients: list[tuple[str, str]]  # (username, address)


def _reference(moment: datetime, last_update: datetime | None) -> datetime:
    return max(moment, last_update) if last_update else moment


def is_due(
    *,
    now: datetime,
    start: datetime | None,
    due: datetime,
    alert: int,
    state: int,
    last_update: datetime | None,
    notified_at: datetime | None,
) -> bool:
    """The rules of data-model.md."""
    if state != 0 or alert < 0:
        return False
    moment = due - timedelta(minutes=alert)
    if notified_at is not None and notified_at >= moment:
        return False
    if moment > now or (start is not None and moment < start):
        return False
    if now - _reference(moment, last_update) > RETRY_WINDOW:
        return False
    # Saved after the notification time: only if it was saved before the due time.
    return last_update is None or last_update <= moment or last_update < due


def _entity_label(db: Session, reminder: Reminder) -> str | None:
    if reminder.entity_type == ENTITY_CUSTOMER:
        company = repo.customer(db, reminder.id_entity)
        return f"Azienda: {company.company}" if company else None
    if reminder.entity_type == ENTITY_CONTACT:
        contact = repo.contact(db, reminder.id_entity)
        if contact is None:
            return None
        name = " ".join(p for p in (contact.first_name, contact.last_name) if p)
        company = repo.customer(db, contact.id_customer) if contact.id_customer else None
        return f"Contatto: {name}" + (f" ({company.company})" if company else "")
    if reminder.entity_type == ENTITY_PROPOSAL:
        proposal = repo.proposal(db, reminder.id_entity)
        if proposal is None:
            return None
        company = repo.customer(db, proposal.id_customer) if proposal.id_customer else None
        return f"Preventivo {proposal.id}" + (f" ({company.company})" if company else "")
    return None


def _recipients(db: Session, reminder: Reminder, report: Report) -> list[tuple[str, str]]:
    usernames = list(dict.fromkeys(split_csv(reminder.users)))
    users = repo.users_by_name(db, usernames)
    found: list[tuple[str, str]] = []
    for username in usernames:
        user = users.get(username.lower())
        address = (user.email or "").strip() if user else ""
        reason = "user_not_found" if user is None else "" if address else "no_email"
        if not reason:
            try:
                validate_email(address)
            except ValueError:
                reason = "invalid_email"
        if reason:
            report.skipped += 1
            log.warning("skipped reminder=%s user=%s reason=%s", reminder.id, username, reason)
        else:
            found.append((username, address))
    if not usernames:
        report.skipped += 1
        log.warning("skipped reminder=%s reason=no_assignees", reminder.id)
    return found


def _prepare(db: Session, reminder: Reminder, type_text: str | None, report: Report) -> _Due | None:
    entity = _entity_label(db, reminder)
    if entity is None:
        report.skipped += 1
        log.warning("skipped reminder=%s reason=entity_not_found", reminder.id)
        return None
    recipients = _recipients(db, reminder, report)
    if not recipients:
        return None
    moment = reminder.due_datetime - timedelta(minutes=reminder.alert)
    text = reminder.text
    if reminder.entity_type == ENTITY_CUSTOMER:
        text = strip_suffix(text)
    return _Due(
        id=reminder.id,
        due=reminder.due_datetime,
        alert=reminder.alert,
        moment=moment,
        limit=_reference(moment, reminder.last_update_datetime) + RETRY_WINDOW,
        previous=reminder.notified_at,
        entity=entity,
        type_label=TYPE_LABELS.get(type_text or "", type_text or ""),
        text=text,
        recipients=recipients,
    )


def _collect(db: Session, start: datetime | None, now: datetime, report: Report) -> list[_Due]:
    due: list[_Due] = []
    for reminder, type_text in repo.candidates(db, now - RETRY_WINDOW):
        reminder_id = reminder.id
        try:
            if not is_due(
                now=now,
                start=start,
                due=reminder.due_datetime,
                alert=reminder.alert,
                state=reminder.state,
                last_update=reminder.last_update_datetime,
                notified_at=reminder.notified_at,
            ):
                continue
            item = _prepare(db, reminder, type_text, report)
        except Exception as exc:  # one bad row must not stop the others
            report.failed += 1
            log.error("failed reminder=%s error=%s", reminder_id, type(exc).__name__)
            continue
        if item:
            due.append(item)
    return due


def _abandon_if_last(item: _Due, now: datetime, report: Report) -> None:
    if now + RUN_EVERY > item.limit:
        report.abandoned += 1
        log.error("abandoned reminder=%s", item.id)


def _deliver(
    db: Session,
    settings: Settings,
    sender: mail.Sender,
    item: _Due,
    now: datetime,
    report: Report,
) -> None:
    claimed = repo.claim(db, item.id, due=item.due, alert=item.alert, moment=item.moment, now=now)
    db.commit()
    if not claimed:
        return
    delivered = 0
    try:
        for username, address in item.recipients:
            try:
                sender.send_message(
                    mail.reminder_message(
                        settings,
                        to=address,
                        entity=item.entity,
                        type_label=item.type_label,
                        due=item.due.strftime("%d/%m/%Y %H:%M"),
                        text=item.text,
                    )
                )
            except _SEND_ERRORS as exc:
                report.failed += 1
                log.error(
                    "failed reminder=%s user=%s error=%s", item.id, username, type(exc).__name__
                )
            else:
                delivered += 1
                report.sent += 1
                log.info("sent reminder=%s user=%s", item.id, username)
    except Exception as exc:
        report.failed += 1
        log.error("failed reminder=%s error=%s", item.id, type(exc).__name__)
    if not delivered:
        repo.restore(db, item.id, claimed=now, previous=item.previous)
        db.commit()
        _abandon_if_last(item, now, report)


def _missing_configuration(settings: Settings) -> list[str]:
    missing = []
    if not settings.reminders_enabled:
        missing.append("REMINDERS_ENABLED")
    if settings.reminders_start_at is None:
        missing.append("REMINDERS_START_AT")
    if not settings.smtp_host:
        missing.append("SMTP_HOST")
    try:
        validate_email(settings.reminder_from_email)
    except ValueError:
        missing.append("REMINDER_FROM_EMAIL")
    return missing


def run(
    db: Session,
    settings: Settings,
    *,
    now: datetime,
    connect: mail.Connect,
    dry_run: bool = False,
) -> Report:
    report = Report()
    if not dry_run and (missing := _missing_configuration(settings)):
        log.error("nothing sent, missing or invalid: %s", ", ".join(missing))
        report.exit_code = 2
        return report

    items = _collect(db, settings.reminders_start_at, now, report)
    if dry_run:
        for item in items:
            for username, _ in item.recipients:
                report.planned.append((item.id, username))
                log.info("would send reminder=%s user=%s", item.id, username)
    elif items:
        # Connect before claiming: with the server down nothing is written.
        connected = False
        try:
            with connect() as sender:
                connected = True
                for item in items:
                    try:
                        _deliver(db, settings, sender, item, now, report)
                    except Exception as exc:
                        db.rollback()
                        report.failed += 1
                        log.error("failed reminder=%s error=%s", item.id, type(exc).__name__)
        except _SEND_ERRORS as exc:
            log.error("mail server error=%s", type(exc).__name__)
            report.exit_code = 1
            # Closing the connection can fail after the sends: only what was not sent counts.
            if not connected:
                for item in items:
                    _abandon_if_last(item, now, report)

    if report.failed:
        report.exit_code = 1
    log.info(
        "done sent=%s failed=%s skipped=%s abandoned=%s planned=%s",
        report.sent,
        report.failed,
        report.skipped,
        report.abandoned,
        len(report.planned),
    )
    return report
