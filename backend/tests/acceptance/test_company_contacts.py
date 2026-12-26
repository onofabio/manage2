"""FR-14 "Contatti" tab of the company page, with the visibility rule FR-AUTH-01."""

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.models.activity import Reminder
from app.models.base import ENTITY_CONTACT
from app.models.contact import Contact
from app.models.history import History
from tests.factories import PASSWORD, make_customer, make_user


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _contact(db: Session, company_id: int, first: str, last: str, **values: object) -> Contact:
    contact = Contact(id_customer=company_id, first_name=first, last_name=last, **values)
    db.add(contact)
    db.flush()
    return contact


def test_fr14_lists_the_contacts_of_the_company(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    _contact(db, acme.id, "Zeno", "Bianchi", role="Acquisti", email="zeno@acme.example")
    key = _contact(db, acme.id, "Mario", "Rossi", key_contact=1, mobile="333 1234567")
    anna = _contact(db, acme.id, "Anna", "Bianchi", opt_out=1, note=None)
    _contact(db, other.id, "Non", "Mostrare")
    db.add(
        Reminder(
            creator_user="admin",
            users="admin",
            id_entity=anna.id,
            entity_type=ENTITY_CONTACT,
            text="richiamare",
            due_datetime=datetime(2026, 2, 1, 9, 0),
            alert=0,
            reminder_type=1,
        )
    )
    db.flush()
    _login(client, "admin")

    response = client.get(f"/api/v1/companies/{acme.id}/contacts")
    assert response.status_code == 200
    rows = response.json()
    # Key contact first, then by last name and first name.
    assert [(r["first_name"], r["last_name"]) for r in rows] == [
        ("Mario", "Rossi"),
        ("Anna", "Bianchi"),
        ("Zeno", "Bianchi"),
    ]
    assert rows[0]["id"] == key.id
    assert rows[0]["key_contact"] is True
    assert rows[0]["mobile"] == "333 1234567"
    assert rows[1]["opt_out"] is True
    assert rows[1]["note"] == ""
    assert rows[1]["reminder_count"] == 1
    assert rows[2]["role"] == "Acquisti"


def test_fr14_company_without_contacts(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    assert client.get(f"/api/v1/companies/{acme.id}/contacts").json() == []


def test_fr_auth_01_contacts_of_a_hidden_company_are_hidden(
    client: TestClient, db: Session
) -> None:
    make_user(db, "anna")
    hidden = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    _contact(db, hidden.id, "Mario", "Rossi")
    _login(client, "anna")
    assert client.get(f"/api/v1/companies/{hidden.id}/contacts").status_code == 404
    assert client.get(f"/api/v1/companies/{mine.id}/contacts").status_code == 200
    assert client.get("/api/v1/companies/999999/contacts").status_code == 404


CONTACT = {
    "title": "Dott.",
    "first_name": "Giulia",
    "last_name": "Bianchi",
    "role": "Acquisti",
    "email": "giulia@acme.example",
    "mobile": "333 7654321",
    "note": "Chiamare al mattino",
    "opt_out": True,
}


def test_fr31_create_contact_from_the_company_page(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _login(client, "admin")

    response = client.post(f"/api/v1/companies/{acme.id}/contacts", json=CONTACT)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["key_contact"] is False
    assert (body["first_name"], body["opt_out"], body["reminder_count"]) == ("Giulia", True, 0)

    stored = db.get(Contact, body["id"])
    assert stored is not None
    assert stored.id_customer == acme.id
    assert stored.opt_out == 1
    events = db.scalars(select(History).where(History.id_entity == stored.id)).all()
    assert [(e.entity_type, e.message) for e in events] == [("CONTACT", "Added contact")]


def test_fr31_no_field_is_mandatory(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    assert client.post(f"/api/v1/companies/{acme.id}/contacts", json={}).status_code == 201
    bad = client.post(f"/api/v1/companies/{acme.id}/contacts", json={"email": "nope"})
    assert bad.status_code == 422


def test_fr31_update_contact(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    contact = _contact(db, acme.id, "Giulia", "Bianchi")
    _login(client, "admin")

    response = client.put(
        f"/api/v1/companies/{acme.id}/contacts/{contact.id}",
        json={**CONTACT, "first_name": "Giulia Maria", "opt_out": False},
    )
    assert response.status_code == 200, response.text
    assert response.json()["first_name"] == "Giulia Maria"
    db.refresh(contact)
    assert (contact.first_name, contact.opt_out) == ("Giulia Maria", 0)


def test_fr18_editing_the_key_contact_updates_the_company(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme", contact="Rossi", contact_first_name="Mario")
    key = _contact(db, acme.id, "Mario", "Rossi", key_contact=1)
    _login(client, "admin")

    response = client.put(
        f"/api/v1/companies/{acme.id}/contacts/{key.id}",
        json={"first_name": "Marco", "last_name": "Rossi", "mobile": "333 1", "email": "m@a.it"},
    )
    assert response.status_code == 200
    assert response.json()["key_contact"] is True
    db.refresh(acme)
    assert (acme.contact_first_name, acme.contact, acme.contact_phone) == (
        "Marco",
        "Rossi",
        "333 1",
    )
    assert acme.contact_email == "m@a.it"

    # customer.contactPhone holds 20 characters: a longer mobile cannot be the key contact's.
    too_long = client.put(
        f"/api/v1/companies/{acme.id}/contacts/{key.id}", json={"mobile": "3" * 21}
    )
    assert too_long.status_code == 422
    assert too_long.json()["detail"]["code"] == "key_contact_mobile_too_long"


def test_fr31_contact_of_another_company_is_404(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    foreign = _contact(db, other.id, "Non", "Mio")
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/contacts/{foreign.id}"
    assert client.put(url, json=CONTACT).status_code == 404


def test_fr_auth_02_contacts_need_edit_rights(client: TestClient, db: Session) -> None:
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_user(db, "anna")
    others = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    contact = _contact(db, others.id, "Mario", "Rossi")

    _login(client, "reader")
    assert client.post(f"/api/v1/companies/{others.id}/contacts", json=CONTACT).status_code == 403
    url = f"/api/v1/companies/{others.id}/contacts/{contact.id}"
    assert client.put(url, json=CONTACT).status_code == 403

    _login(client, "anna")
    assert client.post(f"/api/v1/companies/{mine.id}/contacts", json=CONTACT).status_code == 201
    assert client.post(f"/api/v1/companies/{others.id}/contacts", json=CONTACT).status_code == 404
