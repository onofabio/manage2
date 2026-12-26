"""Contacts page: list (FR-30), create, update and delete (FR-31), with FR-AUTH-01/02/03."""

from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Note, Reminder
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER
from app.models.contact import Contact
from app.models.history import History
from tests.factories import PASSWORD, make_customer, make_note, make_reminder, make_user

URL = "/api/v1/contacts"


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _contact(db: Session, company_id: int | None, last: str | None, **values: Any) -> Contact:
    contact = Contact(id_customer=company_id, last_name=last, **values)
    db.add(contact)
    db.flush()
    return contact


def _names(client: TestClient, **params: Any) -> list[str]:
    response = client.get(URL, params=params)
    assert response.status_code == 200, response.text
    return [i["last_name"] for i in response.json()["items"]]


def _history(db: Session, message: str) -> list[tuple[int, str]]:
    events = db.scalars(select(History).where(History.message == message)).all()
    return [(e.id_entity, e.entity_type) for e in events]


def test_fr30_lists_contacts_with_and_without_company(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    rossi = _contact(db, acme.id, "Rossi", first_name="Mario", key_contact=1)
    _contact(db, 0, "Bianchi", first_name="Anna")
    _contact(db, 999999, "Orfano", key_contact=1)  # its company no longer exists
    _contact(db, None, None)
    for state in (0, 1):
        db.add(
            Reminder(
                creator_user="admin", users="admin", id_entity=rossi.id,
                entity_type=ENTITY_CONTACT, text="x", due_datetime=datetime(2026, 2, 1, 9, 0),
                alert=0, reminder_type=1, state=state,
            )
        )  # fmt: skip
    db.flush()
    _login(client, "admin")

    body = client.get(URL).json()
    assert body["total"] == 4
    # By last name; contacts without a name come last.
    assert [i["last_name"] for i in body["items"]] == ["Bianchi", "Orfano", "Rossi", ""]
    bianchi, orphan, mario, _ = body["items"]
    assert (bianchi["company_id"], bianchi["company"]) == (None, "")
    assert (orphan["company_id"], orphan["key_contact"]) == (None, False)
    assert (mario["company_id"], mario["company"], mario["key_contact"]) == (acme.id, "Acme", True)
    assert mario["reminder_count"] == 1  # open ones only
    assert (mario["can_edit"], mario["can_delete"]) == (True, True)


def test_fr30_sort_and_pages(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme, zeta = make_customer(db, "Acme"), make_customer(db, "Zeta")
    _contact(db, zeta.id, "Alfa", phone="051 9", email="b@x.it")
    _contact(db, acme.id, "Beta", office_phone="051 1", email="a@x.it")
    _contact(db, 0, "Gamma")
    _login(client, "admin")

    assert _names(client, direction="desc") == ["Gamma", "Beta", "Alfa"]
    # Empty values last in both directions.
    assert _names(client, sort="company") == ["Beta", "Alfa", "Gamma"]
    assert _names(client, sort="company", direction="desc") == ["Alfa", "Beta", "Gamma"]
    assert _names(client, sort="phone") == ["Beta", "Alfa", "Gamma"]
    for sort in ("role", "email", "mobile", "reminder_count"):
        assert len(_names(client, sort=sort)) == 3
    assert _names(client, page_size=2, page=2) == ["Gamma"]
    assert client.get(URL, params={"sort": "vip"}).status_code == 422


@pytest.mark.parametrize(
    "search", ["mario rossi", "Rossi  Mario", "acme", "mario@", "333 12", "acquisti"]
)
def test_fr30_search(client: TestClient, db: Session, search: str) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _contact(
        db, acme.id, "Rossi", first_name="Mario", email="mario@a.it", mobile="333 123",
        role="Acquisti",
    )  # fmt: skip
    _contact(db, 0, "Verdi", first_name="Luca")
    _login(client, "admin")
    assert _names(client, search=search) == ["Rossi"]
    assert _names(client, search="%") == []


def test_fr30_filters(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme", assigned_user="anna,luca")
    _contact(db, acme.id, "Chiave", key_contact=1)
    _contact(db, acme.id, "Fuori", opt_out=1)
    _contact(db, 0, "Sola")
    _login(client, "admin")
    assert _names(client, assigned_user="luca") == ["Chiave", "Fuori"]
    assert _names(client, has_company=True) == ["Chiave", "Fuori"]
    assert _names(client, has_company=False) == ["Sola"]
    assert _names(client, key_contact=True) == ["Chiave"]
    assert _names(client, opt_out=True) == ["Fuori"]
    assert _names(client, opt_out=False) == ["Chiave", "Sola"]


def test_fr_auth_01_only_contacts_of_visible_companies(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    mine = make_customer(db, "Mia", assigned_user="anna")
    others = make_customer(db, "Altrui", assigned_user="luca")
    _contact(db, mine.id, "Mio")
    hidden = _contact(db, others.id, "Nascosto")
    alone = _contact(db, 0, "Solo")

    assert client.get(URL).status_code == 401
    _login(client, "anna")
    body = client.get(URL).json()
    assert ([i["last_name"] for i in body["items"]], body["total"]) == (["Mio"], 1)
    for contact in (hidden, alone):
        assert client.put(f"{URL}/{contact.id}", json={}).status_code == 404
        assert client.delete(f"{URL}/{contact.id}").status_code == 404

    _login(client, "reader")
    items = client.get(URL).json()["items"]
    assert [i["can_edit"] for i in items] == [False, False, False]
    assert client.put(f"{URL}/{alone.id}", json={}).status_code == 403
    assert client.delete(f"{URL}/{alone.id}").status_code == 403


def test_fr31_create_with_and_without_company(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _login(client, "admin")

    linked = client.post(URL, json={"last_name": " Rossi ", "company_id": acme.id})
    assert linked.status_code == 201, linked.text
    body = linked.json()
    assert (body["last_name"], body["company"], body["key_contact"]) == ("Rossi", "Acme", False)
    alone = client.post(URL, json={"last_name": "Solo"}).json()
    stored = db.get(Contact, alone["id"])
    assert stored is not None and stored.id_customer == 0  # legacy value for "no company"
    assert _history(db, "Added contact") == [
        (body["id"], ENTITY_CONTACT),
        (alone["id"], ENTITY_CONTACT),
    ]
    assert client.post(URL, json={"email": "nope"}).status_code == 422
    assert client.post(URL, json={"company_id": 999999}).status_code == 404


def test_fr31_without_full_rights_the_company_is_mandatory(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    mine = make_customer(db, "Mia", assigned_user="anna")
    others = make_customer(db, "Altrui", assigned_user="luca")
    contact = _contact(db, mine.id, "Mio")
    _login(client, "anna")

    for response in (
        client.post(URL, json={"last_name": "X"}),
        client.put(f"{URL}/{contact.id}", json={"last_name": "X", "company_id": None}),
    ):
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "company_required"
    assert client.post(URL, json={"company_id": others.id}).status_code == 404
    assert client.post(URL, json={"company_id": mine.id}).status_code == 201


def test_fr31_company_options_are_the_editable_ones(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_customer(db, "La Acme")
    make_customer(db, "Acme", assigned_user="reader")
    make_customer(db, "Zeta")
    url = f"{URL}/company-options"
    _login(client, "admin")
    found = client.get(url, params={"search": "acm"}).json()
    assert [c["company"] for c in found] == ["Acme", "La Acme"]  # "starts with" first
    assert len(client.get(url).json()) == 3
    _login(client, "reader")
    assert [c["company"] for c in client.get(url).json()] == ["Acme"]


def test_fr31_update_and_move_to_another_company(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme, zeta = make_customer(db, "Acme"), make_customer(db, "Zeta")
    contact = _contact(db, acme.id, "Rossi", vip=1)
    _login(client, "admin")
    url = f"{URL}/{contact.id}"

    moved = client.put(url, json={"last_name": "Rossi", "opt_out": True, "company_id": zeta.id})
    assert moved.status_code == 200, moved.text
    assert (moved.json()["company"], moved.json()["opt_out"]) == ("Zeta", True)
    assert client.put(url, json={"last_name": "Rossi"}).json()["company_id"] is None
    db.refresh(contact)
    assert (contact.id_customer, contact.vip) == (0, 1)  # hidden columns are kept
    assert _history(db, "Updated contact") == [(contact.id, ENTITY_CONTACT)] * 2


def test_fr18_key_contact_updates_the_company_and_cannot_move(
    client: TestClient, db: Session
) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme", contact="Rossi")
    zeta = make_customer(db, "Zeta")
    key = _contact(db, acme.id, "Rossi", key_contact=1)
    _login(client, "admin")
    url = f"{URL}/{key.id}"

    assert client.put(url, json={"last_name": "Neri", "company_id": acme.id}).status_code == 200
    db.refresh(acme)
    assert acme.contact == "Neri"
    for company_id in (zeta.id, None):
        locked = client.put(url, json={"last_name": "Neri", "company_id": company_id})
        assert locked.status_code == 422
        assert locked.json()["detail"]["code"] == "key_contact_company_locked"


def test_fr31_delete_removes_notes_and_reminders(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme", contact="Chiave")
    contact = _contact(db, acme.id, "Rossi")
    note, reminder = make_note(db, acme), make_reminder(db, acme)
    for record in (note, reminder):
        record.id_entity, record.entity_type = contact.id, ENTITY_CONTACT
    # Same id, other entity type: not the contact's.
    other = make_note(db, acme)
    other.id_entity = contact.id
    db.flush()
    _login(client, "admin")

    assert client.delete(f"{URL}/{contact.id}").status_code == 204
    db.expire_all()
    assert db.get(Contact, contact.id) is None
    assert db.scalars(select(Note.id)).all() == [other.id]
    assert db.scalars(select(Reminder.id)).all() == []
    assert _history(db, "Deleted contact") == [(acme.id, ENTITY_CUSTOMER)]
    db.refresh(acme)
    assert acme.contact == "Chiave"
    assert client.delete(f"{URL}/{contact.id}").status_code == 404

    alone = _contact(db, 0, "Solo")
    alone_id = alone.id
    assert client.delete(f"{URL}/{alone_id}").status_code == 204
    assert (alone_id, ENTITY_CONTACT) in _history(db, "Deleted contact")


def test_fr18_deleted_key_contact_does_not_come_back(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme", contact="Rossi", contact_first_name="Mario")
    key = _contact(db, acme.id, "Rossi", first_name="Mario", key_contact=1)
    _login(client, "admin")
    assert client.delete(f"{URL}/{key.id}").status_code == 204

    url = f"/api/v1/companies/{acme.id}"
    company = client.get(url).json()
    assert (company["contact_first_name"], company["contact_last_name"]) == ("", "")
    assert client.put(url, json=company).status_code == 200
    assert client.get(URL).json()["total"] == 0


def test_fr_auth_03_only_admins_delete_contacts(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    contact = _contact(db, acme.id, "Rossi")
    _login(client, "anna")
    item = client.get(URL).json()["items"][0]
    assert (item["can_edit"], item["can_delete"]) == (True, False)
    assert client.delete(f"{URL}/{contact.id}").status_code == 403

    monkeypatch.setattr(get_settings(), "only_admin_can_delete", False)
    assert client.get(URL).json()["items"][0]["can_delete"] is True
    assert client.delete(f"{URL}/{contact.id}").status_code == 204
