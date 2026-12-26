from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity import Note, NoteType


def note_types(db: Session) -> list[NoteType]:
    return list(db.scalars(select(NoteType).order_by(NoteType.id)).all())


def get_note_type(db: Session, type_id: int) -> NoteType | None:
    return db.get(NoteType, type_id)


def list_for_entity(db: Session, entity_type: str, entity_id: int) -> list[tuple[Note, str]]:
    """Notes of an entity with their type label, newest first (legacy order)."""
    query = (
        select(Note, NoteType.text)
        .outerjoin(NoteType, NoteType.id == Note.note_type)
        .where(Note.entity_type == entity_type, Note.id_entity == entity_id)
        .order_by(Note.note_datetime.desc(), Note.id.desc())
    )
    return [(note, text or "") for note, text in db.execute(query).all()]


def get_for_entity(db: Session, entity_type: str, entity_id: int, note_id: int) -> Note | None:
    note = db.get(Note, note_id)
    if note is None or note.entity_type != entity_type or note.id_entity != entity_id:
        return None
    return note
