"""Schemas of the company form (FR-14 "Dati generali"). No field is mandatory (FR-DATA-01b)."""

from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field
from pydantic.networks import validate_email


def _email(value: str) -> str:
    value = value.strip()
    if value:
        validate_email(value)
    return value


def _tinytext(value: str) -> str:
    """TINYTEXT columns hold at most 255 bytes."""
    if len(value.encode("utf-8")) > 255:
        raise ValueError("too_long")
    return value


Email = Annotated[str, AfterValidator(_email)]
TinyText = Annotated[str, AfterValidator(_tinytext)]


class CompanyWrite(BaseModel):
    """Visible fields of `customer` (SPEC 4.2). Lengths are the column sizes of the legacy table."""

    company: str = Field("", max_length=255)
    legal_status: str = Field("", max_length=30)
    type: str = Field("other", max_length=50)
    active: bool = True
    assigned_users: list[Annotated[str, Field(max_length=100)]] = []
    referrer: int | None = None
    status: str = Field("", max_length=50)
    priority: str = Field("Normal", max_length=50)

    vat: str = Field("", max_length=20)
    cf: str = Field("", max_length=20)
    url: str = Field("", max_length=255)

    address: str = Field("", max_length=5000)
    zip: str = Field("", max_length=5)
    city: str = Field("", max_length=100)
    province: str = Field("", max_length=50)
    nation: str = Field("", max_length=100)
    telephone: str = Field("", max_length=20)
    fax: str = Field("", max_length=20)
    email: Annotated[Email, Field(max_length=255)] = ""
    pec: Annotated[Email, Field(max_length=100)] = ""

    address_operational: str = Field("", max_length=250)
    zip_operational: str = Field("", max_length=10)
    city_operational: str = Field("", max_length=100)
    province_operational: str = Field("", max_length=100)
    nation_operational: str = Field("", max_length=100)
    telephone_operational: str = Field("", max_length=50)
    fax_operational: str = Field("", max_length=50)
    email_operational: Annotated[Email, Field(max_length=100)] = ""
    pec_operational: Annotated[Email, Field(max_length=100)] = ""

    employees: str = Field("", max_length=255)
    revenue: str = Field("", max_length=255)

    contact_title: str = Field("", max_length=50)
    contact_first_name: str = Field("", max_length=255)
    contact_last_name: str = Field("", max_length=255)
    contact_role: str = Field("", max_length=100)
    contact_email: Annotated[Email, Field(max_length=255)] = ""
    contact_phone: str = Field("", max_length=20)

    notes: TinyText = ""


class CompanyCounts(BaseModel):
    """Number of related records, shown on the tabs of the company page."""

    contacts: int
    notes: int
    reminders: int
    proposals: int
    attachments: int


class CompanyDeletionSummary(BaseModel):
    """FR-19: what is deleted with the company, shown before the confirmation. Unlike the tab
    counters it includes closed reminders and the records of contacts and proposals."""

    contacts: int
    proposals: int
    orders_and_invoices: int  # already counted in `proposals`
    notes: int
    reminders: int
    attachments: int


class CompanyRead(BaseModel):
    """Stored values as they are (FR-DATA-01b): legacy data may break the rules of
    CompanyWrite, which apply only on write. Same fields as CompanyWrite."""

    company: str
    legal_status: str
    type: str
    active: bool
    assigned_users: list[str]
    referrer: int | None
    status: str
    priority: str
    vat: str
    cf: str
    url: str
    address: str
    zip: str
    city: str
    province: str
    nation: str
    telephone: str
    fax: str
    email: str
    pec: str
    address_operational: str
    zip_operational: str
    city_operational: str
    province_operational: str
    nation_operational: str
    telephone_operational: str
    fax_operational: str
    email_operational: str
    pec_operational: str
    employees: str
    revenue: str
    contact_title: str
    contact_first_name: str
    contact_last_name: str
    contact_role: str
    contact_email: str
    contact_phone: str
    notes: str

    id: int
    insert_datetime: datetime | None
    last_update_datetime: datetime | None
    counts: CompanyCounts
    can_edit: bool
    # FR-AUTH-03: may delete the records of the company (notes, reminders).
    can_delete: bool


class Option(BaseModel):
    id: int
    value: str


class CompanyFormOptions(BaseModel):
    types: list[str]
    statuses: list[str]
    priorities: list[str]
    legal_statuses: list[str]
    referrers: list[Option]
    users: list[str]
