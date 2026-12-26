"""FR-19, FR-AUTH-03, FR-DATA-05, FR-DATA-06 / AC-19: deletion of a company."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Attachment, Note, Reminder
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.proposal import Proposal, ProposalItem
from tests.factories import (
    PASSWORD,
    make_customer,
    make_note,
    make_proposal,
    make_reminder,
    make_user,
)

URL = "/api/v1/companies"
MODELS = (Customer, Contact, Proposal, ProposalItem, Note, Reminder, Attachment)


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _full_company(db: Session, name: str) -> Customer:
    """A company with a contact and an order; company, contact and order each have a note, a
    reminder (closed on the contact) and an attachment."""
    company = make_customer(db, name)
    contact = Contact(id_customer=company.id, key_contact=0, last_name="Rossi")
    proposal = make_proposal(db, company)
    proposal.status = "order"
    db.add_all(
        [contact, ProposalItem(id_proposal=proposal.id, description="Sito", amount=10, discount=0)]
    )
    db.flush()
    now = datetime(2026, 1, 1, 9, 0)
    for entity_type, entity_id in (
        (ENTITY_CUSTOMER, company.id),
        (ENTITY_CONTACT, contact.id),
        (ENTITY_PROPOSAL, proposal.id),
    ):
        note, reminder = make_note(db, company), make_reminder(db, company)
        for record in (note, reminder):
            record.entity_type, record.id_entity = entity_type, entity_id
        reminder.state = 1 if entity_type == ENTITY_CONTACT else 0
        db.add(
            Attachment(
                user="admin",
                id_entity=entity_id,
                entity_type=entity_type,
                file_name="a.pdf",
                path="a.pdf",
                insert_datetime=now,
                last_update_datetime=now,
            )
        )
    db.flush()
    return company


def _totals(db: Session) -> dict[str, int]:
    return {m.__tablename__: db.scalar(select(func.count()).select_from(m)) or 0 for m in MODELS}


def test_ac19_deletes_the_company_with_everything_linked(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _full_company(db, "Resta")
    only_other = _totals(db)
    acme = _full_company(db, "Acme")
    acme_id = acme.id
    _login(client, "admin")

    summary = client.get(f"{URL}/{acme_id}/deletion-summary")
    assert summary.status_code == 200
    assert summary.json() == {
        "contacts": 1,
        "proposals": 1,
        "orders_and_invoices": 1,
        "notes": 3,
        "reminders": 3,
        "attachments": 3,
    }

    assert client.delete(f"{URL}/{acme_id}").status_code == 204
    db.expire_all()
    assert _totals(db) == only_other  # nothing left behind, nothing taken from the other one
    assert db.scalars(select(Customer.company)).all() == ["Resta"]
    event = db.scalars(select(History).where(History.message.like("Deleted%"))).one()
    assert (event.message, event.id_entity, event.entity_type, event.user) == (
        "Deleted customer: Acme",
        acme_id,
        ENTITY_CUSTOMER,
        "admin",
    )
    assert client.get(f"{URL}/{acme_id}").status_code == 404
    assert client.delete(f"{URL}/{acme_id}").status_code == 404


def test_ac_auth_03_only_admins_delete_companies(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_user(db, "anna")
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    mine = make_customer(db, "Mia", assigned_user="anna")
    others = make_customer(db, "Altrui", assigned_user="luca")
    mine_url, others_url = f"{URL}/{mine.id}", f"{URL}/{others.id}"

    _login(client, "anna")
    monkeypatch.setattr(get_settings(), "only_admin_can_delete", True)
    assert client.delete(mine_url).status_code == 403
    assert client.get(f"{mine_url}/deletion-summary").status_code == 403
    assert client.delete(others_url).status_code == 404  # FR-AUTH-01: not visible

    monkeypatch.setattr(get_settings(), "only_admin_can_delete", False)
    _login(client, "reader")
    assert client.delete(mine_url).status_code == 403  # visible, not editable
    _login(client, "anna")
    assert client.delete(mine_url).status_code == 204
    assert db.scalars(select(Customer.company)).all() == ["Altrui"]


def test_fr_data_06_proposal_attachments_go_with_the_proposal(
    client: TestClient, db: Session
) -> None:
    make_user(db, "admin", admin=True)
    acme = _full_company(db, "Acme")
    proposal_id = db.scalars(select(Proposal.id)).one()
    _login(client, "admin")
    assert client.delete(f"{URL}/{acme.id}/proposals/{proposal_id}").status_code == 204
    for model in (Note, Reminder, Attachment):
        types = db.scalars(select(model.entity_type)).all()
        assert sorted(types) == [ENTITY_CONTACT, ENTITY_CUSTOMER]
