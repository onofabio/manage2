"""Company page, "Promemoria" tab: list, create, update, close/reopen and delete the reminders
of a company (FR-60, FR-61, FR-64)."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.visibility import can_delete_company_records
from app.models.activity import Reminder
from app.models.base import ENTITY_CUSTOMER
from app.models.csv_list import join_csv
from app.models.customer import Customer
from app.models.history import History
from app.models.user import User
from app.repositories import company_detail as company_repo
from app.repositories import reminders as repo
from app.repositories import users as users_repo
from app.schemas.reminder import (
    REMINDER_TEXT_MAX,
    REMINDER_USERS_MAX,
    CompanyReminderItem,
    CompanyReminderWrite,
    ReminderOptions,
    ReminderTypeOption,
)
from app.services import ics
from app.services.assignees import check_assignees
from app.services.company_detail import load_editable, load_visible
from app.services.reminder_invites import Invites, Snapshot, snapshot
from app.services.reminder_text import COMPANY_SUFFIX, strip_suffix

# Legacy history messages (crm-php classes/Reminder.php), read by the daily report. Same
# convention as the notes: "Added/Updated reminder" store the id of the REMINDER with the
# entity type of its parent, "Deleted reminder" the id of the parent.
HISTORY_REMINDER_ADDED = "Added reminder"
HISTORY_REMINDER_UPDATED = "Updated reminder"
HISTORY_REMINDER_DELETED = "Deleted reminder"

STATE_OPEN = 0
STATE_CLOSED = 1


def stored_text(text: str, company: Customer) -> str:
    return f"{text}{COMPANY_SUFFIX}{company.company}"


def options(db: Session) -> ReminderOptions:
    return ReminderOptions(
        types=[ReminderTypeOption(id=t.id, text=t.text or "") for t in repo.reminder_types(db)],
        users=users_repo.usernames(db),
    )


def _item(reminder: Reminder, type_text: str) -> CompanyReminderItem:
    return CompanyReminderItem(
        id=reminder.id,
        reminder_type=reminder.reminder_type,
        reminder_type_text=type_text,
        text=strip_suffix(reminder.text),
        due_datetime=reminder.due_datetime,
        alert=reminder.alert,
        users=reminder.assigned_users,
        creator_user=reminder.creator_user or "",
        closed=reminder.state != STATE_OPEN,
        insert_datetime=reminder.insert_datetime,
        last_update_datetime=reminder.last_update_datetime,
    )


def sort_key(item: CompanyReminderItem) -> tuple[int, float, int]:
    """Open reminders first, soonest due first; then closed ones, latest first."""
    due = item.due_datetime.timestamp() if item.due_datetime else 0.0
    if item.closed:
        return (1, -due, -item.id)
    return (0, due if item.due_datetime else float("inf"), item.id)


def _history(db: Session, entity_id: int, user: User, message: str) -> None:
    company_repo.add_history(
        db,
        History(
            history_datetime=now_local(),
            id_entity=entity_id,
            entity_type=ENTITY_CUSTOMER,
            user=user.username,
            message=message,
        ),
    )


def _invalid(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": code})


def _apply(db: Session, reminder: Reminder, company: Customer, data: CompanyReminderWrite) -> str:
    reminder_type = repo.get_reminder_type(db, data.reminder_type)
    if reminder_type is None:
        raise _invalid("invalid_reminder_type")
    # Assignees removed from `users` may stay, but at least one must still exist (FR-60).
    check_assignees(db, data.users, reminder.assigned_users, require_active=True)
    users = join_csv(data.users)
    if len(users.encode("utf-8")) > REMINDER_USERS_MAX:
        raise _invalid("users_too_long")
    text = stored_text(data.text, company)
    if len(text.encode("utf-8")) > REMINDER_TEXT_MAX:
        raise _invalid("text_too_long")
    reminder.reminder_type = reminder_type.id
    reminder.text = text
    reminder.due_datetime = data.due_datetime
    reminder.alert = data.alert
    reminder.users = users
    reminder.last_update_datetime = now_local()
    return reminder_type.text or ""


def _type_text(db: Session, reminder: Reminder) -> str:
    reminder_type = repo.get_reminder_type(db, reminder.reminder_type)
    return (reminder_type.text or "") if reminder_type else ""


def _load_reminder(db: Session, company_id: int, reminder_id: int) -> Reminder:
    reminder = repo.get_for_entity(db, ENTITY_CUSTOMER, company_id, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="reminder_not_found")
    return reminder


def _snapshot(reminder: Reminder, company: Customer, type_text: str) -> Snapshot:
    return snapshot(reminder, company=company.company, type_text=type_text)


def export_ics(db: Session, user: User, company_id: int, reminder_id: int) -> bytes:
    """FR-62: whoever sees the company can download it. Nothing is written."""
    company = load_visible(db, user, company_id)
    reminder = _load_reminder(db, company.id, reminder_id)
    event = _snapshot(reminder, company, _type_text(db, reminder)).event
    return ics.calendar(event, "PUBLISH")


def list_reminders(db: Session, user: User, company_id: int) -> list[CompanyReminderItem]:
    """Reminders are visible to whoever sees the company (FR-AUTH-01), as the notes."""
    load_visible(db, user, company_id)
    items = [_item(r, t) for r, t in repo.list_for_entity(db, ENTITY_CUSTOMER, company_id)]
    return sorted(items, key=sort_key)


def create_reminder(
    db: Session, user: User, company_id: int, data: CompanyReminderWrite, invites: Invites
) -> CompanyReminderItem:
    company = load_editable(db, user, company_id)
    now = now_local()
    reminder = Reminder(
        creator_user=user.username,
        id_entity=company.id,
        entity_type=ENTITY_CUSTOMER,
        state=STATE_OPEN,
        insert_datetime=now,
    )
    type_text = _apply(db, reminder, company, data)
    db.add(reminder)
    db.flush()
    _history(db, reminder.id, user, HISTORY_REMINDER_ADDED)
    db.commit()
    invites.saved(db, None, _snapshot(reminder, company, type_text), closed=False)
    return _item(reminder, type_text)


def update_reminder(
    db: Session,
    user: User,
    company_id: int,
    reminder_id: int,
    data: CompanyReminderWrite,
    invites: Invites,
) -> CompanyReminderItem:
    """The creator does not change, as in the legacy app."""
    company = load_editable(db, user, company_id)
    reminder = _load_reminder(db, company.id, reminder_id)
    before = _snapshot(reminder, company, _type_text(db, reminder))
    type_text = _apply(db, reminder, company, data)
    _history(db, reminder.id, user, HISTORY_REMINDER_UPDATED)
    db.commit()
    after = _snapshot(reminder, company, type_text)
    invites.saved(db, before, after, closed=reminder.state != STATE_OPEN)
    return _item(reminder, type_text)


def set_state(
    db: Session, user: User, company_id: int, reminder_id: int, closed: bool
) -> CompanyReminderItem:
    """FR-64: close or reopen. The legacy app wrote no history; FR-DATA-05 asks for it."""
    company = load_editable(db, user, company_id)
    reminder = _load_reminder(db, company.id, reminder_id)
    reminder.state = STATE_CLOSED if closed else STATE_OPEN
    reminder.last_update_datetime = now_local()
    _history(db, reminder.id, user, HISTORY_REMINDER_UPDATED)
    db.commit()
    return _item(reminder, _type_text(db, reminder))


def delete_reminder(
    db: Session, user: User, company_id: int, reminder_id: int, invites: Invites
) -> None:
    """FR-AUTH-03: physical delete (the legacy schema has no soft delete), logged in history."""
    company = load_visible(db, user, company_id)
    if not can_delete_company_records(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    reminder = _load_reminder(db, company.id, reminder_id)
    item = _snapshot(reminder, company, _type_text(db, reminder))
    db.delete(reminder)
    _history(db, company.id, user, HISTORY_REMINDER_DELETED)
    db.commit()
    invites.deleted(db, [item])
