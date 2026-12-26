"""Assigned users of companies and reminders (SPEC 4.2, FR-60).

The legacy `users` table has no active flag: an "active" user is one that still exists there.
Usernames of users removed in the meantime stay in the comma-separated columns: they are kept
when a record is saved again, but nobody can newly assign them.
"""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories import users as users_repo


def check_assignees(
    db: Session, assigned: list[str], current: list[str], *, require_active: bool = False
) -> None:
    """422 `invalid_users` when a newly added username does not exist, or (with
    `require_active`) when no assigned user exists any more."""
    existing = users_repo.existing_usernames(db, assigned) if assigned else set()
    added = set(assigned) - set(current)
    if not added <= existing or (require_active and not existing):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": "invalid_users"}
        )
