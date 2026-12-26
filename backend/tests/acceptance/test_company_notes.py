"""FR-14 "Note" tab of the company page (FR-70), with FR-AUTH-01/02/03."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Note, NoteType
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER
from app.models.history import History
from tests.factories import PASSWORD, make_customer, make_user


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _types(db: Session) -> None:
    for type_id, text in ((1, "Free note"), (2, "Call"), (3, "Meeting")):
        db.add(NoteType(id=type_id, text=text))
    db.flush()


def _note(
    db: Session, entity_id: int, text: str, when: datetime, *, entity_type: str = ENTITY_CUSTOMER
) -> Note:
    note = Note(
        user="luca",
        id_entity=entity_id,
        entity_type=entity_type,
        text=text,
        note_datetime=when,
        insert_datetime=when,
        last_update_datetime=when,
        note_type=2,
    )
    db.add(note)
    db.flush()
    return note


NOTE = {"note_type": 3, "text": "  Incontro in sede  ", "note_datetime": "2026-12-20T10:30"}


def test_fr70_note_types(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    _types(db)
    _login(client, "anna")
    response = client.get("/api/v1/notes/types")
    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "text": "Free note"},
        {"id": 2, "text": "Call"},
        {"id": 3, "text": "Meeting"},
    ]


def test_fr70_lists_the_notes_of_the_company_newest_first(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    _note(db, acme.id, "vecchia", datetime(2025, 3, 1, 9, 0))
    _note(db, acme.id, "recente", datetime(2026, 5, 1, 15, 30))
    _note(db, other.id, "di un'altra azienda", datetime(2026, 6, 1, 9, 0))
    # Same id, other entity type: a contact's note is not the company's.
    _note(db, acme.id, "di un contatto", datetime(2026, 6, 1, 9, 0), entity_type=ENTITY_CONTACT)
    _login(client, "admin")

    response = client.get(f"/api/v1/companies/{acme.id}/notes")
    assert response.status_code == 200
    rows = response.json()
    assert [r["text"] for r in rows] == ["recente", "vecchia"]
    assert rows[0]["note_type_text"] == "Call"
    assert rows[0]["user"] == "luca"
    assert rows[0]["note_datetime"] == "2026-05-01T15:30:00"


def test_fr_auth_01_notes_of_a_hidden_company_are_hidden(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    hidden = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    _note(db, mine.id, "scritta da luca", datetime(2026, 1, 1, 9, 0))
    _login(client, "anna")
    assert client.get(f"/api/v1/companies/{hidden.id}/notes").status_code == 404
    # Whoever sees the company sees all its notes, not only their own.
    assert [n["text"] for n in client.get(f"/api/v1/companies/{mine.id}/notes").json()] == [
        "scritta da luca"
    ]


def test_fr70_create_note(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=int(Permission.EDIT_ALL | Permission.READ_ALL))
    _types(db)
    acme = make_customer(db, "Acme")
    _login(client, "anna")

    response = client.post(f"/api/v1/companies/{acme.id}/notes", json=NOTE)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["text"], body["user"], body["note_type_text"]) == (
        "Incontro in sede",
        "anna",
        "Meeting",
    )
    stored = db.get(Note, body["id"])
    assert stored is not None
    assert (stored.entity_type, stored.id_entity) == (ENTITY_CUSTOMER, acme.id)
    assert stored.note_datetime == datetime(2026, 12, 20, 10, 30)
    assert stored.insert_datetime is not None
    # Legacy convention read by the daily report: id of the note, type of the parent.
    events = db.scalars(select(History).where(History.message == "Added note")).all()
    assert [(e.id_entity, e.entity_type, e.user) for e in events] == [
        (stored.id, ENTITY_CUSTOMER, "anna")
    ]
    assert client.get(f"/api/v1/companies/{acme.id}").json()["counts"]["notes"] == 1


def test_fr70_note_without_date_is_dated_now(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    response = client.post(f"/api/v1/companies/{acme.id}/notes", json={"note_type": 1, "text": "x"})
    assert response.status_code == 201
    assert response.json()["note_datetime"] is not None


def test_fr70_note_validation(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/notes"
    assert client.post(url, json={"note_type": 1, "text": "   "}).status_code == 422
    unknown = client.post(url, json={"note_type": 99, "text": "x"})
    assert unknown.status_code == 422
    assert unknown.json()["detail"]["code"] == "invalid_note_type"


def test_fr70_update_note_keeps_the_author(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    note = _note(db, acme.id, "prima", datetime(2026, 1, 1, 9, 0))
    _login(client, "admin")

    response = client.put(f"/api/v1/companies/{acme.id}/notes/{note.id}", json=NOTE)
    assert response.status_code == 200, response.text
    assert (response.json()["text"], response.json()["user"]) == ("Incontro in sede", "luca")
    db.refresh(note)
    assert (note.note_type, note.text) == (3, "Incontro in sede")
    events = db.scalars(select(History).where(History.message == "Updated note")).all()
    assert [e.id_entity for e in events] == [note.id]


def test_fr70_note_of_another_company_is_404(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    foreign = _note(db, other.id, "non mia", datetime(2026, 1, 1, 9, 0))
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/notes/{foreign.id}"
    assert client.put(url, json=NOTE).status_code == 404
    assert client.delete(url).status_code == 404


def test_fr_auth_02_notes_need_edit_rights(client: TestClient, db: Session) -> None:
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_user(db, "anna")
    _types(db)
    others = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    note = _note(db, others.id, "nota", datetime(2026, 1, 1, 9, 0))

    _login(client, "reader")
    assert client.get(f"/api/v1/companies/{others.id}/notes").status_code == 200
    assert client.post(f"/api/v1/companies/{others.id}/notes", json=NOTE).status_code == 403
    url = f"/api/v1/companies/{others.id}/notes/{note.id}"
    assert client.put(url, json=NOTE).status_code == 403

    _login(client, "anna")
    assert client.post(f"/api/v1/companies/{mine.id}/notes", json=NOTE).status_code == 201
    assert client.post(f"/api/v1/companies/{others.id}/notes", json=NOTE).status_code == 404


def test_fr_auth_03_only_admins_delete_notes(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    note = _note(db, acme.id, "da eliminare", datetime(2026, 1, 1, 9, 0))
    url = f"/api/v1/companies/{acme.id}/notes/{note.id}"

    _login(client, "anna")
    company = client.get(f"/api/v1/companies/{acme.id}").json()
    assert (company["can_edit"], company["can_delete"]) == (True, False)
    assert client.delete(url).status_code == 403

    _login(client, "admin")
    assert client.get(f"/api/v1/companies/{acme.id}").json()["can_delete"] is True
    assert client.delete(url).status_code == 204
    assert db.get(Note, note.id) is None
    events = db.scalars(select(History).where(History.message == "Deleted note")).all()
    assert [(e.id_entity, e.entity_type) for e in events] == [(acme.id, ENTITY_CUSTOMER)]


def test_fr_auth_03_assigned_users_delete_when_the_setting_is_off(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "only_admin_can_delete", False)
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    note = _note(db, acme.id, "da eliminare", datetime(2026, 1, 1, 9, 0))
    _login(client, "anna")
    assert client.delete(f"/api/v1/companies/{acme.id}/notes/{note.id}").status_code == 204


def test_fr71_company_list_says_which_rows_are_editable(client: TestClient, db: Session) -> None:
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_customer(db, "Altrui", assigned_user="luca")
    make_customer(db, "Mia", assigned_user="reader")
    _login(client, "reader")
    items = client.get("/api/v1/companies").json()["items"]
    assert {i["company"]: i["can_edit"] for i in items} == {"Altrui": False, "Mia": True}
