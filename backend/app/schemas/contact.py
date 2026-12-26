from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.company_form import Email


class CompanyContactItem(BaseModel):
    """Row of the "Contatti" tab of the company page (FR-14, columns of SPEC 4.2)."""

    id: int
    key_contact: bool
    title: str
    first_name: str
    last_name: str
    role: str
    email: str
    phone: str
    mobile: str
    office_phone: str
    office_phone2: str
    email2: str
    website: str
    note: str
    opt_out: bool
    reminder_count: int


class CompanyContactWrite(BaseModel):
    """Visible fields of `contacts` (SPEC 4.2). Lengths are the legacy column sizes; no field is
    mandatory. The key-contact flag is not editable here: it follows the company form (FR-18)."""

    title: str = Field("", max_length=50)
    first_name: str = Field("", max_length=50)
    last_name: str = Field("", max_length=100)
    role: str = Field("", max_length=100)
    email: Annotated[Email, Field(max_length=100)] = ""
    email2: Annotated[Email, Field(max_length=100)] = ""
    phone: str = Field("", max_length=100)
    mobile: str = Field("", max_length=50)
    office_phone: str = Field("", max_length=75)
    office_phone2: str = Field("", max_length=59)
    website: str = Field("", max_length=100)
    note: str = Field("", max_length=5000)
    opt_out: bool = False


class ContactSortField(StrEnum):
    name = "name"
    company = "company"
    role = "role"
    email = "email"
    phone = "phone"
    mobile = "mobile"
    reminder_count = "reminder_count"


class ContactListParams(BaseModel):
    """FR-30: pagination, sorting, free-text search and filters of the contacts page."""

    page: int = Field(1, ge=1)
    page_size: int = Field(100, ge=1, le=500)
    sort: ContactSortField = ContactSortField.name
    direction: Literal["asc", "desc"] = "asc"
    search: str | None = Field(None, max_length=100)
    assigned_user: str | None = Field(None, max_length=100)
    has_company: bool | None = None
    key_contact: bool | None = None
    opt_out: bool | None = None


class ContactListItem(CompanyContactItem):
    """Row of the contacts page. `company_id` is None when the contact has no company."""

    company_id: int | None
    company: str
    can_edit: bool
    can_delete: bool


class ContactWrite(CompanyContactWrite):
    """FR-31 from the contacts page: the company is optional and can be changed."""

    company_id: int | None = None


class ContactCompanyOption(BaseModel):
    id: int
    company: str
