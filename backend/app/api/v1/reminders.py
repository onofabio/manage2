from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.reminder import ReminderOptions
from app.services import company_reminders

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.get("/options")
def reminder_options(db: DbSession, _user: CurrentUser) -> ReminderOptions:
    """Values of `reminderTypes` and the assignable users for the reminder form (FR-60)."""
    return company_reminders.options(db)
