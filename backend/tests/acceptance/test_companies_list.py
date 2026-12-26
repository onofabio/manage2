"""FR-10 (list), FR-11 (search), FR-12 (filters), FR-AUTH-01 (visibility) for companies."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.models.lookup import Referrer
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


def _names(client: TestClient, **params: str | int) -> list[str]:
    response = client.get(URL, params=params)
    assert response.status_code == 200, response.text
    return [item["company"] for item in response.json()["items"]]


def test_fr10_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_fr10_list_columns_and_counters(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(
        db,
        "Acme srl",
        contact="Rossi",
        contact_first_name="Mario",
        city="Milano",
        country="MI",
        state="Italia",
        status="Cliente attivo",
        assigned_user="anna, luca",
    )
    make_proposal(db, acme)
    make_proposal(db, acme)
    make_note(db, acme)
    make_reminder(db, acme)
    _login(client, "admin")

    body = client.get(URL).json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["page_size"] == 100
    item = body["items"][0]
    assert item["company"] == "Acme srl"
    assert item["contact"] == "Mario Rossi"
    assert (item["city"], item["province"], item["nation"]) == ("Milano", "MI", "Italia")
    assert item["assigned_users"] == ["anna", "luca"]
    assert item["insert_datetime"] == "2026-01-01T09:00:00"
    assert (item["proposal_count"], item["note_count"], item["reminder_count"]) == (2, 1, 1)


def test_fr10_pagination(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    for i in range(5):
        make_customer(db, f"Azienda {i}")
    _login(client, "admin")

    body = client.get(URL, params={"page": 2, "page_size": 2}).json()
    assert body["total"] == 5
    assert [i["company"] for i in body["items"]] == ["Azienda 2", "Azienda 3"]
    assert client.get(URL, params={"page": 0}).status_code == 422


def test_fr10_sorting(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_customer(db, "Beta", city="Roma")
    alfa = make_customer(db, "Alfa", city="Torino")
    make_customer(db, "Gamma", city="Ancona")
    make_proposal(db, alfa)
    _login(client, "admin")

    assert _names(client) == ["Alfa", "Beta", "Gamma"]
    assert _names(client, sort="company", direction="desc") == ["Gamma", "Beta", "Alfa"]
    assert _names(client, sort="city") == ["Gamma", "Beta", "Alfa"]
    assert _names(client, sort="proposal_count", direction="desc")[0] == "Alfa"
    assert client.get(URL, params={"sort": "password"}).status_code == 422


def test_fr11_search(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_customer(db, "Acme srl", vat="01234567890")
    make_customer(db, "Bianchi spa", contact="Verdi")
    make_customer(db, "Carta snc", city_operational="Bologna")
    make_customer(db, "100% Bio", city="Parma")
    _login(client, "admin")

    assert _names(client, search="acme") == ["Acme srl"]
    assert _names(client, search="4567") == ["Acme srl"]
    assert _names(client, search="verdi") == ["Bianchi spa"]
    assert _names(client, search="bologna") == ["Carta snc"]
    assert _names(client, search="parma") == ["100% Bio"]
    assert _names(client, search="%") == ["100% Bio"]


def test_fr12_filters(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    referrer = Referrer(value="Fiera")
    db.add(referrer)
    db.flush()
    make_customer(
        db,
        "Uno",
        active=1,
        type="customer",
        priority="High",
        status="Cliente attivo",
        assigned_user="anna",
        telephone="051 123456",
        vat="IT111",
        referrer=referrer.id,
    )
    make_customer(db, "Due", active=0, type="lead", priority="Low", assigned_user="luca,annamaria")
    _login(client, "admin")

    assert _names(client, active="true") == ["Uno"]
    assert _names(client, active="false") == ["Due"]
    assert _names(client, type="lead") == ["Due"]
    assert _names(client, priority="High") == ["Uno"]
    assert _names(client, status="Cliente attivo") == ["Uno"]
    assert _names(client, assigned_user="anna") == ["Uno"]
    assert _names(client, assigned_user="annamaria") == ["Due"]
    assert _names(client, telephone="123") == ["Uno"]
    assert _names(client, vat="IT1") == ["Uno"]
    assert _names(client, referrer=referrer.id) == ["Uno"]
    assert _names(client, type="customer", active="false") == []


def test_fr_auth_01_user_without_read_all_sees_only_assigned(
    client: TestClient, db: Session
) -> None:
    make_user(db, "anna", perms=0)
    make_customer(db, "Mia", assigned_user="luca, anna")
    make_customer(db, "Altrui", assigned_user="luca")
    make_customer(db, "Nessuno", assigned_user=None)
    _login(client, "anna")

    body = client.get(URL).json()
    assert body["total"] == 1
    assert [i["company"] for i in body["items"]] == ["Mia"]
    assert _names(client, assigned_user="luca") == ["Mia"]


def test_fr_auth_01_read_all_and_admin_see_everything(client: TestClient, db: Session) -> None:
    make_user(db, "luca", perms=int(Permission.READ_ALL))
    make_customer(db, "Mia", assigned_user="anna")
    make_customer(db, "Altrui", assigned_user="")
    _login(client, "luca")
    assert client.get(URL).json()["total"] == 2


def test_filter_options(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    db.add(Referrer(value="Fiera"))
    make_customer(db, "Uno", assigned_user="carla, anna")
    make_customer(db, "Due", assigned_user="Bruno,carla")
    db.flush()

    _login(client, "admin")
    options = client.get(f"{URL}/filters").json()
    assert "customer" in options["types"]
    assert options["users"] == ["admin", "anna"]
    assert [r["value"] for r in options["referrers"]] == ["Fiera"]
    # Users no longer in `users` but still assigned to a company (FR-12).
    assert options["former_users"] == ["Bruno", "carla"]

    _login(client, "anna")
    anna = client.get(f"{URL}/filters").json()
    assert anna["users"] == ["anna"]
    assert anna["former_users"] == []
