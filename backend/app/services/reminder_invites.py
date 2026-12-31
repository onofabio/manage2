"""Calendar invitations of the company reminders (FR-62).

The messages are built while the database session is open and sent after the response: a mail
problem never fails or undoes a save. The log never holds addresses or reminder texts.
"""

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from email.headerregistry import Address
from email.message import EmailMessage

from pydantic.networks import validate_email
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.config import Settings
from app.models.activity import Reminder
from app.repositories import reminder_notifications as repo
from app.services import ics, mail
from app.services.reminder_text import TYPE_LABELS, strip_suffix

log = logging.getLogger(__name__)

_SUBJECTS = {"new": "Invito", "update": "Aggiornato", "cancel": "Annullato"}


@dataclass(frozen=True)
class Snapshot:
    """A reminder as it was at one moment; `text` is without the legacy suffix."""

    event: ics.Event
    users: tuple[str, ...]
    reminder_type: int
    text: str

    def same_as(self, other: "Snapshot") -> bool:
        return (
            (self.event.due, self.event.alert, self.reminder_type, self.text)
            == (other.event.due, other.event.alert, other.reminder_type, other.text)
        ) and set(self.users) == set(other.users)

    @property
    def future(self) -> bool:
        return self.event.due > now_local()


def snapshot(reminder: Reminder, *, company: str, type_text: str) -> Snapshot:
    text = strip_suffix(reminder.text)
    label = TYPE_LABELS.get(type_text, type_text) or "Promemoria"
    title = mail.one_line(f"{label} – {company}")
    event = ics.Event(
        reminder_id=reminder.id,
        title=title,
        description=text,
        due=reminder.due_datetime,
        alert=reminder.alert,
    )
    return Snapshot(event, tuple(reminder.assigned_users), reminder.reminder_type, text)


def _message(settings: Settings, to: str, item: Snapshot, kind: str) -> EmailMessage:
    method: ics.Method = "CANCEL" if kind == "cancel" else "REQUEST"
    content = ics.calendar(item.event, method, organizer=settings.reminder_from_email, attendee=to)
    due = item.event.due.strftime("%d/%m/%Y %H:%M")
    message = EmailMessage()
    message["Subject"] = f"{_SUBJECTS[kind]}: {item.event.title} – {due}"
    message["From"] = Address(
        display_name=mail.one_line(settings.reminder_from_name),
        addr_spec=settings.reminder_from_email,
    )
    message["To"] = to
    intro = (
        "Appuntamento annullato." if kind == "cancel" else "Aggiungi l'appuntamento al calendario."
    )
    message.set_content(f"{intro}\n\n{item.event.title}\n{due}\n\n{item.text}\n")
    message.add_alternative(content.decode("utf-8"), subtype="calendar", params={"method": method})
    message.add_attachment(content, maintype="application", subtype="ics", filename="invito.ics")
    return message


class Invites:
    """Built per request; `send` queues the delivery of the messages."""

    def __init__(self, settings: Settings, send: Callable[[list[EmailMessage]], None]) -> None:
        self.settings = settings
        self._send = send

    def _enabled(self) -> bool:
        if not self.settings.invites_enabled:
            return False
        try:
            validate_email(self.settings.reminder_from_email)
        except ValueError:
            log.error("invites not sent, missing or invalid: REMINDER_FROM_EMAIL")
            return False
        if not self.settings.smtp_host:
            log.error("invites not sent, missing: SMTP_HOST")
            return False
        return True

    def _addresses(self, db: Session, usernames: Iterable[str], reminder_id: int) -> list[str]:
        names = list(dict.fromkeys(usernames))
        users = repo.users_by_name(db, names)
        found = []
        for name in names:
            user = users.get(name.lower())
            address = (user.email or "").strip() if user else ""
            try:
                validate_email(address)
            except ValueError:
                log.warning("invite skipped reminder=%s user=%s", reminder_id, name)
            else:
                found.append(address)
        return found

    def _queue(self, db: Session, batches: list[tuple[str, Snapshot, Iterable[str]]]) -> None:
        """Never raises: the reminder is already saved or deleted."""
        try:
            messages = [
                _message(self.settings, to, item, kind)
                for kind, item, usernames in batches
                for to in self._addresses(db, usernames, item.event.reminder_id)
            ]
            if messages:
                self._send(messages)
        except Exception as exc:
            log.error("invites not prepared error=%s", type(exc).__name__)

    def saved(self, db: Session, before: Snapshot | None, after: Snapshot, *, closed: bool) -> None:
        """After a create (`before` is None) or an update."""
        if not self._enabled() or (before and before.same_as(after)):
            return
        batches: list[tuple[str, Snapshot, Iterable[str]]] = []
        previous = before.users if before else ()
        if before and before.future:
            removed = [u for u in previous if u not in after.users]
            batches.append(("cancel", before, removed))
        if after.future and not closed:
            event_changed = before is not None and not before.same_as(
                Snapshot(after.event, before.users, after.reminder_type, after.text)
            )
            added = [u for u in after.users if u not in previous]
            kept = [u for u in after.users if u in previous]
            batches.append(("new", after, added))
            if event_changed:
                batches.append(("update", after, kept))
        self._queue(db, batches)

    def deleted(self, db: Session, items: list[Snapshot]) -> None:
        if self._enabled():
            self._queue(db, [("cancel", item, item.users) for item in items if item.future])


def deliver(connect: mail.Connect, messages: list[EmailMessage]) -> None:
    """Runs after the response: errors are logged, there is no retry."""
    try:
        with connect() as sender:
            for message in messages:
                try:
                    sender.send_message(message)
                except Exception as exc:
                    log.error("invite failed error=%s", type(exc).__name__)
    except Exception as exc:
        log.error("invites mail server error=%s", type(exc).__name__)
