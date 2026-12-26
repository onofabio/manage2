"""Company page, "Note" tab: list, create, update and delete the notes of a company (FR-70)."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.visibility import can_delete_company_records
from app.models.activity import Note
from app.models.base import ENTITY_CUSTOMER
from app.models.history import History
from app.models.user import User
from app.repositories import company_detail as company_repo
from app.repositories import notes as repo
from app.schemas.note import CompanyNoteItem, CompanyNoteWrite, NoteTypeOption
from app.services.company_detail import load_editable, load_visible

# Legacy history messages (crm-php classes/Note.php), read by the daily report. As in the
# legacy app, "Added/Updated note" store the id of the NOTE with the entity type of its
# parent, and "Deleted note" the id of the parent: the daily report relies on it.
HISTORY_NOTE_ADDED = "Added note"
HISTORY_NOTE_UPDATED = "Updated note"
HISTORY_NOTE_DELETED = "Deleted note"


def note_types(db: Session) -> list[NoteTypeOption]:
    return [NoteTypeOption(id=t.id, text=t.text) for t in repo.note_types(db)]


def _item(note: Note, type_text: str) -> CompanyNoteItem:
    return CompanyNoteItem(
        id=note.id,
        note_type=note.note_type,
        note_type_text=type_text,
        text=note.text,
        user=note.user,
        note_datetime=note.note_datetime,
        insert_datetime=note.insert_datetime,
        last_update_datetime=note.last_update_datetime,
    )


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


def _apply(db: Session, note: Note, data: CompanyNoteWrite) -> str:
    note_type = repo.get_note_type(db, data.note_type)
    if note_type is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_note_type"},
        )
    note.note_type = note_type.id
    note.text = data.text
    note.note_datetime = data.note_datetime or now_local()
    note.last_update_datetime = now_local()
    return note_type.text


def _load_note(db: Session, company_id: int, note_id: int) -> Note:
    note = repo.get_for_entity(db, ENTITY_CUSTOMER, company_id, note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="note_not_found")
    return note


def list_notes(db: Session, user: User, company_id: int) -> list[CompanyNoteItem]:
    """Notes are visible to whoever sees the company (FR-AUTH-01), whoever wrote them."""
    load_visible(db, user, company_id)
    return [_item(n, t) for n, t in repo.list_for_entity(db, ENTITY_CUSTOMER, company_id)]


def create_note(
    db: Session, user: User, company_id: int, data: CompanyNoteWrite
) -> CompanyNoteItem:
    company = load_editable(db, user, company_id)
    note = Note(
        user=user.username,
        id_entity=company.id,
        entity_type=ENTITY_CUSTOMER,
        insert_datetime=now_local(),
    )
    type_text = _apply(db, note, data)
    db.add(note)
    db.flush()
    _history(db, note.id, user, HISTORY_NOTE_ADDED)
    db.commit()
    return _item(note, type_text)


def update_note(
    db: Session, user: User, company_id: int, note_id: int, data: CompanyNoteWrite
) -> CompanyNoteItem:
    """The author does not change, as in the legacy app."""
    company = load_editable(db, user, company_id)
    note = _load_note(db, company.id, note_id)
    type_text = _apply(db, note, data)
    _history(db, note.id, user, HISTORY_NOTE_UPDATED)
    db.commit()
    return _item(note, type_text)


def delete_note(db: Session, user: User, company_id: int, note_id: int) -> None:
    """FR-AUTH-03: physical delete (the legacy schema has no soft delete), logged in history."""
    company = load_visible(db, user, company_id)
    if not can_delete_company_records(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    note = _load_note(db, company.id, note_id)
    db.delete(note)
    _history(db, company.id, user, HISTORY_NOTE_DELETED)
    db.commit()
