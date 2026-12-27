"""FR-14 (company page, "Dati generali"), FR-17, FR-18, FR-DATA-01, FR-DATA-05, FR-AUTH-01/02."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.lookup import CustomerLegalStatus, Referrer
from tests.factories import (
    PASSWORD,
    make_customer,
    make_note,
    make_proposal,
    make_reminder,
    make_user,
)

URL = "/api/v1/companies"


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _payload(**values: Any) -> dict[str, Any]:
    data: dict[str, Any] = {"company": "Acme srl", "vat": "01234567890", "city": "Bologna"}
    data.update(values)
    return data


def test_fr14_create_with_no_mandatory_fields(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")

    response = client.post(URL, json={})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["company"] == ""
    assert body["active"] is True
    assert body["type"] == "other"
    assert body["priority"] == "Normal"
    assert body["insert_datetime"] is not None


def test_fr14_create_then_read(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    make_user(db, "luca")
    referrer = Referrer(value="Fiera")
    db.add_all([referrer, CustomerLegalStatus(name="Srl")])
    db.flush()
    _login(client, "admin")

    response = client.post(
        URL,
        json=_payload(
            legal_status="Srl",
            type="customer",
            referrer=referrer.id,
            status="Contacted",
            assigned_users=["anna", "luca"],
            province="BO",
            nation="Italia",
            email="info@acme.example",
            notes="Cliente storico",
        ),
    )
    assert response.status_code == 201, response.text
    company_id = response.json()["id"]

    body = client.get(f"{URL}/{company_id}").json()
    assert body["company"] == "Acme srl"
    assert body["legal_status"] == "Srl"
    assert body["referrer"] == referrer.id
    assert body["assigned_users"] == ["anna", "luca"]
    assert (body["province"], body["nation"]) == ("BO", "Italia")
    assert body["can_edit"] is True
    assert body["counts"] == {
        "contacts": 0,
        "notes": 0,
        "reminders": 0,
        "proposals": 0,
        "attachments": 0,
    }

    stored = db.get(Customer, company_id)
    assert stored is not None
    assert stored.assigned_user == "anna,luca"  # legacy CSV column
    assert (stored.country, stored.state) == ("BO", "Italia")


def test_fr14_update(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    company = make_customer(db, "Vecchio nome", city="Roma")
    _login(client, "admin")

    response = client.put(f"{URL}/{company.id}", json=_payload(company="Nuovo nome", active=False))
    assert response.status_code == 200, response.text
    assert response.json()["company"] == "Nuovo nome"
    assert response.json()["active"] is False
    assert response.json()["city"] == "Bologna"


def test_fr14_counts_of_related_records(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    company = make_customer(db, "Acme")
    make_proposal(db, company)
    make_note(db, company)
    make_note(db, company)
    make_reminder(db, company)
    db.add(Contact(id_customer=company.id, first_name="Mario", last_name="Rossi"))
    db.flush()
    _login(client, "admin")

    counts = client.get(f"{URL}/{company.id}").json()["counts"]
    assert counts == {"contacts": 1, "notes": 2, "reminders": 1, "proposals": 1, "attachments": 0}


def test_fr14_unknown_company_is_404(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")
    assert client.get(f"{URL}/999999").status_code == 404
    assert client.put(f"{URL}/999999", json={}).status_code == 404


def test_fr14_email_format_is_checked_only_when_filled(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")
    assert client.post(URL, json=_payload(email="not-an-email")).status_code == 422
    assert client.post(URL, json=_payload(email="", pec="")).status_code == 201


def test_fr14_lengths_follow_the_legacy_columns(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")
    assert client.post(URL, json=_payload(zip="123456")).status_code == 422
    assert client.post(URL, json=_payload(notes="è" * 200)).status_code == 422  # 400 bytes


def test_ac_data_01_duplicate_name_or_vat_is_rejected(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    existing = make_customer(db, "ACME Srl", vat="01234567890")
    make_customer(db, "Senza partita iva", vat="")
    _login(client, "admin")

    by_name = client.post(URL, json=_payload(company="ACME Srl", vat=""))
    assert by_name.status_code == 409
    assert by_name.json()["detail"] == {"code": "company_exists", "field": "company"}
    by_vat = client.post(URL, json=_payload(company="Altra", vat="01234567890"))
    assert by_vat.status_code == 409
    assert by_vat.json()["detail"]["field"] == "vat"

    # Empty values are never duplicates; a company does not clash with itself.
    assert client.post(URL, json=_payload(company="", vat="")).status_code == 201
    assert client.post(URL, json=_payload(company="Nuova", vat="")).status_code == 201
    same = client.put(f"{URL}/{existing.id}", json=_payload(company="ACME Srl"))
    assert same.status_code == 200


def test_fr18_key_contact_creates_and_updates_contact(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")

    company_id = client.post(
        URL,
        json=_payload(
            contact_first_name="Mario",
            contact_last_name="Rossi",
            contact_role="CEO",
            contact_email="mario@acme.example",
            contact_phone="333 1234567",
        ),
    ).json()["id"]
    client.put(
        f"{URL}/{company_id}", json=_payload(contact_first_name="Maria", contact_last_name="Rossi")
    )

    contacts = db.scalars(select(Contact).where(Contact.id_customer == company_id)).all()
    assert len(contacts) == 1
    assert contacts[0].key_contact == 1
    assert (contacts[0].first_name, contacts[0].last_name) == ("Maria", "Rossi")


def test_fr18_no_contact_without_a_name(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")
    company_id = client.post(URL, json=_payload(contact_email="x@acme.example")).json()["id"]
    assert db.scalars(select(Contact).where(Contact.id_customer == company_id)).all() == []


def test_fr_data_05_history_uses_legacy_messages(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _login(client, "admin")
    company_id = client.post(URL, json=_payload()).json()["id"]
    client.put(f"{URL}/{company_id}", json=_payload(city="Modena"))

    events = db.scalars(
        select(History).where(History.id_entity == company_id).order_by(History.id)
    ).all()
    assert [(e.entity_type, e.user, e.message) for e in events] == [
        ("CUSTOMER", "admin", "Added customer"),
        ("CUSTOMER", "admin", "Updated customer"),
    ]


def test_fr_auth_01_company_of_others_is_hidden(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    other = make_customer(db, "Altrui", assigned_user="luca")
    _login(client, "anna")
    assert client.get(f"{URL}/{other.id}").status_code == 404
    assert client.put(f"{URL}/{other.id}", json=_payload()).status_code == 404


def test_fr_auth_01_creator_without_read_all_is_assigned(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    make_user(db, "luca")
    _login(client, "anna")
    response = client.post(URL, json=_payload(assigned_users=["luca"]))
    assert response.status_code == 201
    assert response.json()["assigned_users"] == ["luca", "anna"]


def test_fr_auth_02_edit_rights(client: TestClient, db: Session) -> None:
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_user(db, "editor", perms=int(Permission.READ_ALL | Permission.EDIT_ALL))
    make_user(db, "anna")
    others = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")

    _login(client, "reader")
    assert client.get(f"{URL}/{others.id}").json()["can_edit"] is False
    assert client.put(f"{URL}/{others.id}", json=_payload()).status_code == 403

    _login(client, "editor")
    assert client.get(f"{URL}/{others.id}").json()["can_edit"] is True
    assert client.put(f"{URL}/{others.id}", json=_payload(company="X")).status_code == 200

    _login(client, "anna")
    assert client.put(f"{URL}/{mine.id}", json=_payload(company="Y", vat="")).status_code == 200


def test_form_options(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    make_user(db, "luca")
    db.add(CustomerLegalStatus(name="Srl"))
    db.flush()
    _login(client, "anna")

    options = client.get(f"{URL}/form-options").json()
    assert options["users"] == ["anna", "luca"]  # every user can be assigned
    assert options["legal_statuses"] == ["Srl"]
    assert "Contacted" in options["statuses"]


def test_ac_data_07_assignees_are_active_users_and_removed_ones_are_kept(
    client: TestClient, db: Session
) -> None:
    """Only existing users can be newly assigned; usernames of removed users already on the
    company stay when it is saved again (they are still shown in the form)."""
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    company = make_customer(db, "Acme", assigned_user="vecchio.utente,anna")
    _login(client, "admin")

    new = client.post(URL, json=_payload(company="Nuova", vat="", assigned_users=["nessuno"]))
    assert new.status_code == 422
    assert new.json()["detail"]["code"] == "invalid_users"

    url = f"{URL}/{company.id}"
    added = client.put(url, json=_payload(assigned_users=["vecchio.utente", "anna", "nessuno"]))
    assert added.status_code == 422
    assert added.json()["detail"]["code"] == "invalid_users"

    kept = client.put(url, json=_payload(assigned_users=["vecchio.utente", "anna", "admin"]))
    assert kept.status_code == 200
    assert kept.json()["assigned_users"] == ["vecchio.utente", "anna", "admin"]

    removed = client.put(url, json=_payload(assigned_users=["admin"]))
    assert removed.json()["assigned_users"] == ["admin"]


def test_fr14_legacy_values_that_fail_validation_are_still_readable(
    client: TestClient, db: Session
) -> None:
    """FR-DATA-01b: formats and lengths are checked on write, never on read."""
    make_user(db, "admin", admin=True)
    company = make_customer(
        db,
        company="Legacy srl",
        email="info@legacy.example;",
        contact_email="a@legacy.example; b@legacy.example",
        notes="è" * 200,
    )
    _login(client, "admin")

    response = client.get(f"{URL}/{company.id}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["email"] == "info@legacy.example;"
    assert body["contact_email"] == "a@legacy.example; b@legacy.example"
    assert body["notes"] == "è" * 200
