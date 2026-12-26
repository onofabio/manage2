"""FR-14 "Preventivi e ordini" tab of the company page (FR-40, FR-41, FR-42, FR-46), with
FR-AUTH-01/02/03, FR-DATA-03 and FR-DATA-06."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Note, Reminder
from app.models.base import ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.customer import Customer
from app.models.history import History
from app.models.proposal import Proposal, ProposalItem, ProposalProduct
from tests.factories import PASSWORD, make_customer, make_user

EDITOR = int(Permission.EDIT_ALL | Permission.READ_ALL)

PROPOSAL: dict[str, Any] = {
    "description": "  Servizi 2027  ",
    "payment_details": "Bonifico 30 gg",
    "notes": "",
    "items": [
        {"code": "OOT - DOM", "description": "Domiciliazione", "amount": "1200.00"},
        {"code": "", "description": "Sala riunioni", "amount": "300.50", "discount": "50.25"},
    ],
}


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _proposal(
    db: Session,
    customer: Customer,
    *,
    status: str = "proposal",
    inserted: date = date(2026, 1, 10),
    items: tuple[tuple[str, float, float], ...] = (("Consulenza", 1000.0, 100.0),),
    invoice: str | None = None,
) -> Proposal:
    proposal = Proposal(
        id_customer=customer.id,
        status=status,
        insert_date=inserted,
        description="Preventivo",
        invoice=invoice,
    )
    proposal.items = [
        ProposalItem(code="ATT", description=d, amount=Decimal(str(a)), discount=Decimal(str(s)))
        for d, a, s in items
    ]
    db.add(proposal)
    db.flush()
    return proposal


def _history(db: Session, prefix: str) -> list[tuple[int, str, str, str | None]]:
    events = db.scalars(
        select(History).where(History.message.startswith(prefix)).order_by(History.id)
    ).all()
    return [(e.id_entity, e.entity_type, e.message, e.user) for e in events]


def test_fr46_products_catalogue(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    db.add_all(
        [
            ProposalProduct(id=1, code="PM-SING", description="Formazione"),
            ProposalProduct(id=2, code="ATT", description="Una tantum"),
        ]
    )
    db.flush()
    _login(client, "anna")
    response = client.get("/api/v1/proposals/products")
    assert response.status_code == 200
    assert response.json() == [
        {"id": 2, "code": "ATT", "description": "Una tantum"},
        {"id": 1, "code": "PM-SING", "description": "Formazione"},
    ]


def test_fr40_lists_the_proposals_of_the_company_newest_first(
    client: TestClient, db: Session
) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    _proposal(db, acme, inserted=date(2025, 3, 1))
    recent = _proposal(
        db,
        acme,
        status="invoice",
        inserted=date(2026, 5, 1),
        items=(("Uno", 1000.0, 100.0), ("Due", 250.5, 0.0)),
        invoice="12/2026",
    )
    _proposal(db, other)
    _login(client, "admin")

    response = client.get(f"/api/v1/companies/{acme.id}/proposals")
    assert response.status_code == 200
    rows = response.json()
    assert [r["insert_date"] for r in rows] == ["2026-05-01", "2025-03-01"]
    first = rows[0]
    assert first["id"] == recent.id
    assert (first["status"], first["invoice"]) == ("invoice", "12/2026")
    assert [i["description"] for i in first["items"]] == ["Uno", "Due"]
    # The discount of an item is an amount in euro (legacy): total = amounts - discounts.
    assert (first["amount"], first["discount"], first["total"]) == ("1250.50", "100.00", "1150.50")


def test_fr_auth_01_proposals_of_a_hidden_company_are_hidden(
    client: TestClient, db: Session
) -> None:
    make_user(db, "anna")
    hidden = make_customer(db, "Altrui", assigned_user="luca")
    _proposal(db, hidden)
    _login(client, "anna")
    assert client.get(f"/api/v1/companies/{hidden.id}/proposals").status_code == 404
    assert client.post(f"/api/v1/companies/{hidden.id}/proposals", json=PROPOSAL).status_code == 404


def test_fr40_create_proposal(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme", active=0)
    _login(client, "anna")

    response = client.post(f"/api/v1/companies/{acme.id}/proposals", json=PROPOSAL)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["status"], body["description"], body["total"]) == (
        "proposal",
        "Servizi 2027",
        "1450.25",
    )
    assert body["insert_date"] == now_local().date().isoformat()
    stored = db.get(Proposal, body["id"])
    assert stored is not None
    assert stored.id_customer == acme.id
    assert [(i.code, i.description, i.amount, i.discount) for i in stored.items] == [
        ("OOT - DOM", "Domiciliazione", Decimal("1200.00"), Decimal("0.00")),
        ("", "Sala riunioni", Decimal("300.50"), Decimal("50.25")),
    ]
    assert acme.active == 1  # FR-DATA-03
    assert _history(db, "Added proposal") == [
        (stored.id, ENTITY_PROPOSAL, "Added proposal", "anna")
    ]


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"description": "  ", "amount": "10"}],
        [{"description": "Riga", "amount": "-1"}],
        [{"description": "Riga", "amount": "10.555"}],
        [{"description": "Riga", "amount": "100000000"}],
        [{"description": "Riga", "amount": "10", "discount": "11"}],
        [{"code": "X" * 21, "description": "Riga", "amount": "10"}],
        [{"description": "X" * 256, "amount": "10"}],
    ],
)
def test_fr40_invalid_items_are_rejected(
    client: TestClient, db: Session, items: list[dict[str, str]]
) -> None:
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    _login(client, "anna")
    response = client.post(
        f"/api/v1/companies/{acme.id}/proposals", json={**PROPOSAL, "items": items}
    )
    assert response.status_code == 422


def test_fr_auth_02_needs_edit_rights(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=int(Permission.READ_ALL))
    acme = make_customer(db, "Acme", assigned_user="luca")
    proposal = _proposal(db, acme)
    _login(client, "anna")
    base = f"/api/v1/companies/{acme.id}/proposals"
    assert client.get(base).status_code == 200
    assert client.post(base, json=PROPOSAL).status_code == 403
    assert client.put(f"{base}/{proposal.id}", json=PROPOSAL).status_code == 403
    assert client.put(f"{base}/{proposal.id}/status", json={"status": "order"}).status_code == 403


def test_fr40_update_replaces_the_items(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    proposal = _proposal(db, acme, items=(("Vecchia", 10.0, 0.0), ("Altra", 20.0, 0.0)))
    _login(client, "anna")

    data = {**PROPOSAL, "items": [{"description": "Nuova", "amount": "99.90"}]}
    response = client.put(f"/api/v1/companies/{acme.id}/proposals/{proposal.id}", json=data)
    assert response.status_code == 200, response.text
    assert response.json()["total"] == "99.90"
    db.expire_all()
    items = db.scalars(select(ProposalItem).where(ProposalItem.id_proposal == proposal.id)).all()
    assert [i.description for i in items] == ["Nuova"]
    assert _history(db, "Updated proposal") == [
        (proposal.id, ENTITY_PROPOSAL, "Updated proposal", "anna")
    ]


def test_fr40_update_of_another_company_proposal_is_404(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    proposal = _proposal(db, other)
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/proposals/{proposal.id}"
    assert client.put(url, json=PROPOSAL).status_code == 404
    assert client.delete(url).status_code == 404


def test_ac41_proposal_to_order(client: TestClient, db: Session) -> None:
    """AC-41: proposal -> order sets orderDate = today, writes history and locks the proposal;
    from order the only step is invoice, which sets invoiceDate."""
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    proposal = _proposal(db, acme)
    _login(client, "anna")
    url = f"/api/v1/companies/{acme.id}/proposals/{proposal.id}"
    today = now_local().date().isoformat()

    # A proposal cannot skip the order.
    skip = client.put(f"{url}/status", json={"status": "invoice"})
    assert skip.status_code == 409
    assert skip.json()["detail"] == {"code": "invalid_status_transition"}

    response = client.put(f"{url}/status", json={"status": "order"})
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["order_date"]) == ("order", today)
    assert _history(db, "Change status to") == [
        (proposal.id, ENTITY_PROPOSAL, "Change status to: order", "anna")
    ]

    locked = client.put(url, json=PROPOSAL)
    assert locked.status_code == 409
    assert locked.json()["detail"] == {"code": "proposal_locked"}
    assert client.put(f"{url}/status", json={"status": "order"}).status_code == 409

    response = client.put(f"{url}/status", json={"status": "invoice"})
    assert response.status_code == 200
    assert (response.json()["status"], response.json()["invoice_date"]) == ("invoice", today)
    assert client.put(f"{url}/status", json={"status": "invoice"}).status_code == 409
    assert client.put(url, json=PROPOSAL).status_code == 409


def test_ac42_invoice_number(client: TestClient, db: Session) -> None:
    """AC-42 (invoice number part): a missing number is visible in the list, and setting it
    writes "Set invoice number". The PDF upload comes with the file storage (SPEC v0.14)."""
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    ordered = _proposal(db, acme, status="order")
    proposal = _proposal(db, acme)
    _login(client, "anna")
    base = f"/api/v1/companies/{acme.id}/proposals"

    response = client.put(
        f"{base}/{ordered.id}/status", json={"status": "invoice", "invoice": " 7/2026 "}
    )
    assert response.status_code == 200
    assert response.json()["invoice"] == "7/2026"

    invoiced = client.put(f"{base}/{proposal.id}/status", json={"status": "order"})
    assert invoiced.status_code == 200
    invoiced = client.put(f"{base}/{proposal.id}/status", json={"status": "invoice"})
    assert invoiced.json()["invoice"] == ""  # the list shows the "missing number" warning

    response = client.put(f"{base}/{proposal.id}/invoice", json={"invoice": "8/2026"})
    assert response.status_code == 200
    assert response.json()["invoice"] == "8/2026"
    # Saving the same number again writes nothing.
    client.put(f"{base}/{proposal.id}/invoice", json={"invoice": "8/2026"})
    assert _history(db, "Set invoice number") == [
        (ordered.id, ENTITY_PROPOSAL, "Set invoice number: 7/2026", "anna"),
        (proposal.id, ENTITY_PROPOSAL, "Set invoice number: 8/2026", "anna"),
    ]
    assert (
        client.put(f"{base}/{proposal.id}/invoice", json={"invoice": "X" * 11}).status_code == 422
    )


def test_fr42_invoice_number_only_on_invoices(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    proposal = _proposal(db, acme, status="order")
    _login(client, "anna")
    response = client.put(
        f"/api/v1/companies/{acme.id}/proposals/{proposal.id}/invoice", json={"invoice": "1"}
    )
    assert response.status_code == 409
    assert response.json()["detail"] == {"code": "not_invoiced"}


@pytest.fixture
def only_admin_can_delete(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "only_admin_can_delete", True)


@pytest.mark.usefixtures("only_admin_can_delete")
def test_ac_auth_03_only_admin_deletes_proposals(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=EDITOR)
    acme = make_customer(db, "Acme")
    proposal = _proposal(db, acme)
    _login(client, "anna")
    assert client.get(f"/api/v1/companies/{acme.id}").json()["can_delete"] is False
    url = f"/api/v1/companies/{acme.id}/proposals/{proposal.id}"
    assert client.delete(url).status_code == 403
    assert db.get(Proposal, proposal.id) is not None


@pytest.mark.usefixtures("only_admin_can_delete")
def test_fr_data_06_delete_proposal_with_its_notes_and_reminders(
    client: TestClient, db: Session
) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    proposal = _proposal(db, acme, status="invoice")
    when = datetime(2026, 1, 1, 9, 0)
    db.add_all(
        [
            Note(
                user="admin",
                id_entity=proposal.id,
                entity_type=ENTITY_PROPOSAL,
                text="nota del preventivo",
                note_datetime=when,
                insert_datetime=when,
                last_update_datetime=when,
                note_type=1,
            ),
            # Same id, other entity type: the company's note stays.
            Note(
                user="admin",
                id_entity=proposal.id,
                entity_type=ENTITY_CUSTOMER,
                text="nota di un'azienda",
                note_datetime=when,
                insert_datetime=when,
                last_update_datetime=when,
                note_type=1,
            ),
            Reminder(
                creator_user="admin",
                users="admin",
                id_entity=proposal.id,
                entity_type=ENTITY_PROPOSAL,
                text="sollecito",
                due_datetime=when,
                alert=0,
                reminder_type=1,
            ),
        ]
    )
    db.flush()
    item_ids = [i.id for i in proposal.items]
    _login(client, "admin")

    response = client.delete(f"/api/v1/companies/{acme.id}/proposals/{proposal.id}")
    assert response.status_code == 204
    db.expire_all()
    assert db.get(Proposal, proposal.id) is None
    assert all(db.get(ProposalItem, i) is None for i in item_ids)
    notes = db.scalars(select(Note).where(Note.id_entity == proposal.id)).all()
    assert [n.entity_type for n in notes] == [ENTITY_CUSTOMER]
    assert db.scalars(select(Reminder).where(Reminder.id_entity == proposal.id)).all() == []
    # The daily report could not load the deleted proposal: the event points at the company.
    assert _history(db, "Deleted proposal") == [
        (acme.id, ENTITY_CUSTOMER, "Deleted proposal", "admin")
    ]
