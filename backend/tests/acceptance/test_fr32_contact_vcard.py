"""AC-32: vCard export of a contact (FR-32), with the visibility of FR-AUTH-01."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, event
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.models.contact import Contact
from tests.factories import PASSWORD, make_customer, make_user


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _contact(db: Session, company_id: int | None = 0, **values: Any) -> Contact:
    contact = Contact(id_customer=company_id, **values)
    db.add(contact)
    db.flush()
    return contact


def _url(contact: Contact) -> str:
    return f"/api/v1/contacts/{contact.id}/vcard"


def _lines(client: TestClient, contact: Contact) -> list[str]:
    response = client.get(_url(contact))
    assert response.status_code == 200, response.text
    text = response.content.decode("utf-8")
    assert text.endswith("\r\n")
    return text.replace("\r\n ", "").split("\r\n")[:-1]


@pytest.fixture
def admin(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")


@pytest.fixture
def writes(connection: Connection) -> Iterator[list[str]]:
    found: list[str] = []

    def record(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        if statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
            found.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    yield found
    event.remove(connection, "before_cursor_execute", record)


@pytest.mark.usefixtures("admin")
def test_fr32_vcard_with_every_field(client: TestClient, db: Session, writes: list[str]) -> None:
    company = make_customer(db, "Acme S.r.l.")
    contact = _contact(
        db,
        company.id,
        title="Dott.ssa",
        first_name="Ada",
        last_name="Rossi",
        role="Responsabile acquisti",
        email="ada@example.com",
        email2="ada2@example.com",
        phone="051 1",
        mobile="333 1",
        office_phone="051 2",
        office_phone2="051 3",
        website="https://example.com/a,b",
        note="nota",
        address="Via Nascosta 1",
        company="Testo libero nascosto",
        vip=1,
    )
    writes.clear()

    lines = _lines(client, contact)

    assert lines == [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:Rossi;Ada;;Dott.ssa;",
        "FN:Dott.ssa Ada Rossi",
        "ORG:Acme S.r.l.",
        "TITLE:Responsabile acquisti",
        "EMAIL;TYPE=INTERNET,PREF:ada@example.com",
        "EMAIL;TYPE=INTERNET:ada2@example.com",
        "TEL;TYPE=VOICE,PREF:051 1",
        "TEL;TYPE=CELL,VOICE:333 1",
        "TEL;TYPE=WORK,VOICE:051 2",
        "TEL;TYPE=WORK,VOICE:051 3",
        "URL:https://example.com/a,b",
        "NOTE:nota",
        "END:VCARD",
    ]
    assert writes == []


@pytest.mark.usefixtures("admin")
def test_fr32_empty_and_dash_values_are_left_out(client: TestClient, db: Session) -> None:
    contact = _contact(db, 999999, first_name="-", last_name=" ", role="-", email="x@example.com")

    assert _lines(client, contact) == [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:;;;;",
        "FN:x@example.com",
        "EMAIL;TYPE=INTERNET,PREF:x@example.com",
        "END:VCARD",
    ]


@pytest.mark.usefixtures("admin")
def test_fr32_name_shown_when_there_is_none(client: TestClient, db: Session) -> None:
    company = make_customer(db, "Acme")

    assert "FN:Acme" in _lines(client, _contact(db, company.id, email="x@example.com"))
    assert "FN:Contatto" in _lines(client, _contact(db))


@pytest.mark.usefixtures("admin")
def test_fr32_text_is_escaped_and_cannot_add_properties(client: TestClient, db: Session) -> None:
    contact = _contact(
        db,
        last_name="Rossi;Verdi",
        role="a, b \\ c",
        note="riga 1\r\nEND:VCARD\nTEL:1\x00",
        website="https://example.com\r\nTEL:2",
    )

    lines = _lines(client, contact)

    assert "N:Rossi\\;Verdi;;;;" in lines
    assert "TITLE:a\\, b \\\\ c" in lines
    assert "NOTE:riga 1\\nEND:VCARD\\nTEL:1" in lines
    assert "URL:https://example.com TEL:2" in lines
    assert not [line for line in lines if line.startswith("TEL")]


@pytest.mark.usefixtures("admin")
def test_fr32_long_lines_are_folded_without_breaking_characters(
    client: TestClient, db: Session
) -> None:
    note = "perché è così " * 20
    contact = _contact(db, last_name="Rossi", note=note)

    raw = client.get(_url(contact)).content

    for line in raw.split(b"\r\n"):
        assert len(line) <= 75
        line.decode("utf-8")  # no character cut in two
    assert f"NOTE:{note.strip()}" in _lines(client, contact)


@pytest.mark.usefixtures("admin")
def test_fr32_headers_and_file_name(client: TestClient, db: Session) -> None:
    contact = _contact(db, first_name='Nicolò "N"', last_name="../D'Amico")

    response = client.get(_url(contact))

    assert response.headers["content-type"] == "text/vcard; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-disposition"] == (
        'attachment; filename="Nicolo N ..D\'Amico.vcf"; '
        "filename*=UTF-8''Nicol%C3%B2%20N%20..D%27Amico.vcf"
    )
    unnamed = _contact(db)
    assert (
        f'filename="contatto-{unnamed.id}.vcf"'
        in (client.get(_url(unnamed)).headers["content-disposition"])
    )


def test_fr32_follows_the_visibility_of_the_contact(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    mine = make_customer(db, "Mia", assigned_user="anna")
    other = make_customer(db, "Altra")
    visible = _contact(db, mine.id, last_name="Rossi")
    hidden = _contact(db, other.id, last_name="Verdi")

    assert client.get(_url(visible)).status_code == 401
    _login(client, "anna")
    assert client.get(_url(visible)).status_code == 200
    for url in (_url(hidden), "/api/v1/contacts/999999/vcard"):
        response = client.get(url)
        assert (response.status_code, response.json()["detail"]) == (404, "contact_not_found")
    _login(client, "reader")  # sees it but cannot edit it
    assert client.get(_url(hidden)).status_code == 200
