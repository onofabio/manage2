"""AC-21, AC-21b, AC-21c, AC-21d: export of the company list (FR-21)."""

import csv
from datetime import datetime
from io import BytesIO, StringIO
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.models.contact import Contact
from app.models.history import History
from app.models.lookup import Referrer
from app.schemas.company_export import ExportField
from app.services import company_export_text
from tests.factories import PASSWORD, make_customer, make_note, make_user

URL = "/api/v1/companies/export"
DEFAULTS = [
    "company", "contact", "city", "province", "nation", "status", "assigned_users",
    "insert_datetime", "proposal_count", "note_count", "reminder_count",
]  # fmt: skip


def login(client: TestClient, username: str, locale: str = "it") -> TestClient:
    data = {"username": username, "password": PASSWORD, "locale": locale}
    assert client.post("/api/v1/auth/login", json=data).status_code == 200
    return client


@pytest.fixture
def api(client: TestClient, db: Session) -> TestClient:
    make_user(db, "anna", admin=True)
    return login(client, "anna")


def export(
    api: TestClient, fields: list[str] | None = None, fmt: str = "csv", **values: Any
) -> Any:
    body = {"format": fmt, "fields": fields or ["company"], **values}
    return api.post(URL, json=body)


def table(response: Any) -> list[list[str]]:
    assert response.status_code == 200, response.text
    return list(csv.reader(StringIO(response.content.decode("utf-8-sig")), delimiter=";"))


def names(response: Any) -> list[str]:
    return [row[0] for row in table(response)[1:]]


def history(db: Session) -> list[str]:
    query = select(History.message).where(History.id_entity == 0).order_by(History.id)
    return [m for m in db.scalars(query) if m]


def test_ac21_every_filtered_company_without_pages(api: TestClient, db: Session) -> None:
    for number in range(130):
        make_customer(db, f"C{number:03d}")

    response = export(api, page=2, page_size=25)

    assert names(response) == [f"C{number:03d}" for number in range(130)]
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"].startswith('attachment; filename="aziende-')
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({"search": "torino"}, ["Beta"]),
        ({"active": False}, ["Beta"]),
        ({"type": "lead"}, ["Beta"]),
        ({"assigned_user": "luca"}, ["Beta"]),
        ({"priority": "High"}, ["Beta"]),
        ({"status": "Goal"}, ["Beta"]),
        ({"telephone": "011"}, ["Beta"]),
        ({"vat": "0099"}, ["Beta"]),
        ({"referrer": 5}, ["Beta"]),
        ({}, ["Acme", "Beta"]),
        ({"direction": "desc"}, ["Beta", "Acme"]),
        ({"sort": "city"}, ["Acme", "Beta"]),
        ({"search": "nessuna"}, []),
    ],
)
def test_ac21_filters_and_order_of_the_list(
    api: TestClient, db: Session, filters: dict[str, object], expected: list[str]
) -> None:
    db.add(Referrer(id=5, value="Fiera"))
    make_customer(db, "Acme", city="Milano", priority="Normal")
    make_customer(
        db, "Beta", city="Torino", active=0, type="lead", assigned_user="luca", priority="High",
        status="Goal", telephone="011 5", vat="00991", referrer=5,
    )  # fmt: skip

    assert names(export(api, **filters)) == expected
    listed = api.get("/api/v1/companies", params=filters).json()
    assert [item["company"] for item in listed["items"]] == expected


def test_ac21_only_visible_companies(client: TestClient, db: Session) -> None:
    make_user(db, "luca", perms=int(Permission.EXPORT_CSV))
    make_customer(db, "Acme", assigned_user="anna")
    make_customer(db, "Beta", assigned_user="anna,luca")

    assert names(export(login(client, "luca"))) == ["Beta"]


def test_ac21d_permission(client: TestClient, db: Session) -> None:
    make_user(db, "vera", perms=int(Permission.READ_ALL | Permission.EDIT_ALL))
    make_customer(db, "Acme")

    assert export(client).status_code == 401
    assert export(login(client, "vera")).status_code == 403
    assert history(db) == []


def test_ac21d_history(api: TestClient, db: Session) -> None:
    make_customer(db, "Acme")

    export(api)
    export(api, fmt="xlsx", search="nessuna")

    assert history(db) == ["Exported companies: 1 (csv)", "Exported companies: 0 (xlsx)"]


def test_ac21b_fields_of_the_list(api: TestClient, db: Session) -> None:
    company = make_customer(
        db, "Acme", contact="Rossi", contact_first_name="Mario", city="Milano", country="MI",
        state="Italia", status="Goal", assigned_user="anna,luca",
    )  # fmt: skip
    make_note(db, company)

    headers, row = table(export(api, DEFAULTS))

    assert headers == [
        "Ragione sociale", "Contatto", "Status", "Assegnato a", "Città", "Provincia", "Nazione",
        "Inserita il", "Preventivi", "Numero di note", "Promemoria aperti",
    ]  # fmt: skip
    assert row == [
        "Acme", "Mario Rossi", "Acquisito", "anna, luca", "Milano", "MI", "Italia",
        "01/01/2026 09:00", "0", "1", "0",
    ]  # fmt: skip


def test_ac21b_every_field(api: TestClient, db: Session) -> None:
    db.add(Referrer(id=5, value="Fiera"))
    make_customer(db, "Acme", referrer=5, cf="-")

    headers, row = table(export(api, [field.value for field in ExportField]))

    assert len(headers) == len(row) == len(ExportField) == len(set(headers))
    values = dict(zip(headers, row, strict=True))
    assert values["Segnalatore"] == "Fiera"
    assert values["Codice fiscale"] == ""
    assert values["Opt-out contatto"] == ""


@pytest.mark.parametrize("field", ["contact_email", "contact_phone"])
def test_ac21b_opt_out_follows_email_and_mobile(api: TestClient, db: Session, field: str) -> None:
    company = make_customer(db, "Acme")
    db.add(Contact(id_customer=company.id, key_contact=1, opt_out=1))
    db.flush()

    headers, row = table(export(api, [field, "company", "company"]))

    assert headers[0] == "Ragione sociale"
    assert headers[-1] == "Opt-out contatto"
    assert len(headers) == 3
    assert row[-1] == "Sì"


@pytest.mark.parametrize("fields", [[], ["password"]])
def test_ac21b_invalid_fields(api: TestClient, fields: list[str]) -> None:
    assert api.post(URL, json={"format": "csv", "fields": fields}).status_code == 422
    assert api.post(URL, json={"format": "pdf", "fields": ["company"]}).status_code == 422


HOSTILE = ["=1+1", "+39 02 123", "-5", "@cmd", 'Rossi; "Figli"\ndi Città']


def test_ac21c_csv_keeps_texts_and_disarms_formulas(api: TestClient, db: Session) -> None:
    for number, value in enumerate(HOSTILE):
        make_customer(db, f"C{number}", notes=value, zip="00100")

    rows = table(export(api, ["company", "zip", "notes"]))[1:]

    assert [row[2] for row in rows] == ["'=1+1", "'+39 02 123", "'-5", "'@cmd", HOSTILE[4]]
    assert {row[1] for row in rows} == {"00100"}


def test_ac21c_xlsx_types(api: TestClient, db: Session) -> None:
    for number, value in enumerate(HOSTILE):
        make_customer(db, f"C{number}", notes=value + "\x01", zip="00100")

    response = export(api, ["company", "zip", "notes", "insert_datetime", "note_count"], "xlsx")

    assert response.headers["content-disposition"].endswith('.xlsx"')
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet is not None
    rows = list(sheet.iter_rows(min_row=2))
    notes = [row[2] for row in rows]
    assert [cell.value for cell in notes] == HOSTILE
    assert {cell.data_type for cell in notes} == {"s"}
    assert rows[0][1].value == "00100"
    assert rows[0][3].value == datetime(2026, 1, 1, 9, 0)
    assert rows[0][4].value == 0


def test_ac21c_english(client: TestClient, db: Session) -> None:
    make_user(db, "anna", admin=True)
    make_customer(db, "Acme", status="Goal", type="customer")
    api = login(client, "anna", "en")

    response = export(api, ["company", "type", "active", "status"])

    assert table(response) == [
        ["Company name", "Type", "Active", "Status"],
        ["Acme", "Customer", "Yes", "Won"],
    ]
    assert 'filename="companies-' in response.headers["content-disposition"]


def test_fr21_every_field_has_a_header() -> None:
    for locale in ("it", "en"):
        headers = [company_export_text.header(field, locale) for field in ExportField]
        assert all(headers) and len(set(headers)) == len(headers)
