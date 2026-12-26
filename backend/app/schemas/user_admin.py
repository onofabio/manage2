"""Schemas of the users page (FR-97), reserved to administrators."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class UserSortField(StrEnum):
    username = "username"
    email = "email"
    role = "role"


class UserListParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(100, ge=1, le=500)
    sort: UserSortField = UserSortField.username
    direction: Literal["asc", "desc"] = "asc"
    search: str | None = Field(None, max_length=100)
    administrator: bool | None = None


class UserListItem(BaseModel):
    """`perms` holds only the permissions of this application (SPEC 3.2): the bits of the
    excluded features still belong to the legacy app and are not shown."""

    id: int
    username: str
    email: str
    is_administrator: bool
    is_superadmin: bool
    perms: int
    # False on the account of the current user, which cannot be deleted or demoted.
    can_delete: bool


class UserUpdate(BaseModel):
    """The username is not here: notes, reminders and companies refer to it by text."""

    email: str = Field("", max_length=150)
    is_administrator: bool = False
    perms: int = Field(0, ge=0)
    # Empty = the password does not change.
    password: str = Field("", max_length=255, repr=False)


class UserCreate(UserUpdate):
    username: str = Field(max_length=100)


class UserDeletionSummary(BaseModel):
    """What stays assigned to the user after the deletion (NFR-16, FR-DATA-07)."""

    companies: int
    open_reminders: int
    # Open reminders without any other existing user: nobody will be notified any more.
    unattended_reminders: int
