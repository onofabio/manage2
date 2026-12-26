from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class CompanySortField(StrEnum):
    company = "company"
    contact = "contact"
    city = "city"
    province = "province"
    nation = "nation"
    status = "status"
    priority = "priority"
    type = "type"
    assigned_users = "assigned_users"
    insert_datetime = "insert_datetime"
    proposal_count = "proposal_count"


class CompanyListParams(BaseModel):
    """FR-10, FR-11, FR-12: pagination, sorting, free-text search and filters."""

    page: int = Field(1, ge=1)
    page_size: int = Field(100, ge=1, le=500)
    sort: CompanySortField = CompanySortField.company
    direction: Literal["asc", "desc"] = "asc"
    search: str | None = Field(None, max_length=100)
    active: bool | None = None
    type: str | None = Field(None, max_length=50)
    assigned_user: str | None = Field(None, max_length=100)
    priority: str | None = Field(None, max_length=50)
    status: str | None = Field(None, max_length=50)
    telephone: str | None = Field(None, max_length=50)
    vat: str | None = Field(None, max_length=20)
    referrer: int | None = None


class CompanyListItem(BaseModel):
    id: int
    company: str
    contact: str
    city: str
    province: str
    nation: str
    status: str
    priority: str
    type: str
    active: bool
    assigned_users: list[str]
    insert_datetime: datetime | None
    proposal_count: int
    reminder_count: int
    note_count: int
    # FR-AUTH-02: the list offers quick actions (new note) only on editable companies.
    can_edit: bool


class ReferrerOption(BaseModel):
    id: int
    value: str


class CompanyFilterOptions(BaseModel):
    """Values for the filter controls of the company list."""

    types: list[str]
    statuses: list[str]
    priorities: list[str]
    referrers: list[ReferrerOption]
    users: list[str]
    # Usernames still in `customer.assignedUser` whose user no longer exists (admins only).
    former_users: list[str] = []
