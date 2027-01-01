"""FR-21: request of the company export."""

from enum import StrEnum
from typing import Literal

from pydantic import Field

from app.schemas.company import CompanyListParams


class ExportField(StrEnum):
    """Exportable fields, in the order of the columns."""

    company = "company"
    contact = "contact"
    legal_status = "legal_status"
    type = "type"
    active = "active"
    status = "status"
    priority = "priority"
    assigned_users = "assigned_users"
    referrer = "referrer"
    vat = "vat"
    cf = "cf"
    employees = "employees"
    revenue = "revenue"
    address = "address"
    zip = "zip"
    city = "city"
    province = "province"
    nation = "nation"
    address_operational = "address_operational"
    zip_operational = "zip_operational"
    city_operational = "city_operational"
    province_operational = "province_operational"
    nation_operational = "nation_operational"
    telephone = "telephone"
    fax = "fax"
    email = "email"
    pec = "pec"
    url = "url"
    telephone_operational = "telephone_operational"
    fax_operational = "fax_operational"
    email_operational = "email_operational"
    pec_operational = "pec_operational"
    contact_title = "contact_title"
    contact_first_name = "contact_first_name"
    contact_last_name = "contact_last_name"
    contact_role = "contact_role"
    contact_email = "contact_email"
    contact_phone = "contact_phone"
    contact_opt_out = "contact_opt_out"
    notes = "notes"
    insert_datetime = "insert_datetime"
    last_update_datetime = "last_update_datetime"
    proposal_count = "proposal_count"
    note_count = "note_count"
    reminder_count = "reminder_count"


class CompanyExportRequest(CompanyListParams):
    """The parameters of the list (`page` and `page_size` are ignored) plus format and fields."""

    format: Literal["csv", "xlsx"]
    fields: list[ExportField] = Field(min_length=1)
