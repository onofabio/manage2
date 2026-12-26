from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.note import NoteTypeOption
from app.services import company_notes

router = APIRouter(prefix="/notes", tags=["notes"])


@router.get("/types")
def note_types(db: DbSession, _user: CurrentUser) -> list[NoteTypeOption]:
    """Values of `noteTypes` for the note form (FR-70)."""
    return company_notes.note_types(db)
