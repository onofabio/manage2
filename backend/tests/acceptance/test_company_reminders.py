"""FR-14 "Promemoria" tab of the company page (FR-60, FR-61, FR-64), FR-71 counters,
with FR-AUTH-01/02/03."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Reminder, ReminderType
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER
from app.models.history import History
from tests.factories import PASSWORD, make_customer, make_user


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _types(db: Session) -> None:
    for type_id, text in ((1, "Call"), (2, "Meeting"), (3, "Email")):
        db.add(ReminderType(id=type_id, text=text))
    db.flush()


def _reminder(
    db: Session,
    entity_id: int,
    text: str,
    due: datetime,
    *,
    state: int = 0,
    entity_type: str = ENTITY_CUSTOMER,
    users: str = "luca",
) -> Reminder:
    reminder = Reminder(
        creator_user="luca",
        users=users,
        id_entity=entity_id,
        entity_type=entity_type,
        text=text,
        due_datetime=due,
        alert=15,
        state=state,
        reminder_type=1,
        insert_datetime=due,
        last_update_datetime=due,
    )
    db.add(reminder)
    db.flush()
    return reminder


REMINDER = {
    "reminder_type": 2,
    "text": "  Richiamare per l'offerta  ",
    "due_datetime": "2027-01-10T09:30",
    "alert": 30,
    "users": ["anna", "luca", "anna"],
}


def test_fr60_reminder_options(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    make_user(db, "luca")
    _types(db)
    _login(client, "anna")
    response = client.get("/api/v1/reminders/options")
    assert response.status_code == 200
    assert response.json() == {
        "types": [
            {"id": 1, "text": "Call"},
            {"id": 2, "text": "Meeting"},
            {"id": 3, "text": "Email"},
        ],
        "users": ["anna", "luca"],
    }


def test_fr60_lists_open_reminders_first(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    _reminder(db, acme.id, "chiuso vecchio", datetime(2025, 1, 1, 9, 0), state=1)
    _reminder(db, acme.id, "aperto lontano - Azienda: Acme", datetime(2027, 6, 1, 9, 0))
    _reminder(db, acme.id, "chiuso recente", datetime(2026, 6, 1, 9, 0), state=1)
    _reminder(db, acme.id, "aperto vicino", datetime(2026, 12, 1, 9, 0))
    _reminder(db, other.id, "di un'altra azienda", datetime(2026, 6, 1, 9, 0))
    _reminder(db, acme.id, "di un contatto", datetime(2026, 6, 1, 9, 0), entity_type=ENTITY_CONTACT)
    _login(client, "admin")

    response = client.get(f"/api/v1/companies/{acme.id}/reminders")
    assert response.status_code == 200
    rows = response.json()
    assert [r["text"] for r in rows] == [
        "aperto vicino",
        "aperto lontano",
        "chiuso recente",
        "chiuso vecchio",
    ]
    assert [r["closed"] for r in rows] == [False, False, True, True]
    first = rows[0]
    assert (first["reminder_type_text"], first["alert"], first["users"]) == ("Call", 15, ["luca"])
    assert (first["creator_user"], first["due_datetime"]) == ("luca", "2026-12-01T09:00:00")


def test_fr61_strips_the_legacy_suffix_in_both_languages(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _reminder(db, acme.id, " - Azienda: Acme\r\nRichiamare - Azienda: Acme", datetime(2026, 1, 1))
    _reminder(db, acme.id, "Call back - Company: Acme Ltd", datetime(2026, 1, 2))
    _login(client, "admin")
    texts = [r["text"] for r in client.get(f"/api/v1/companies/{acme.id}/reminders").json()]
    assert texts == [" - Azienda: Acme\r\nRichiamare", "Call back"]


def test_fr_auth_01_reminders_of_a_hidden_company_are_hidden(
    client: TestClient, db: Session
) -> None:
    make_user(db, "anna")
    hidden = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    _reminder(db, mine.id, "assegnato a luca", datetime(2026, 1, 1, 9, 0))
    _login(client, "anna")
    assert client.get(f"/api/v1/companies/{hidden.id}/reminders").status_code == 404
    # Whoever sees the company sees all its reminders, not only those assigned to them.
    rows = client.get(f"/api/v1/companies/{mine.id}/reminders").json()
    assert [r["text"] for r in rows] == ["assegnato a luca"]


def test_fr60_create_reminder(client: TestClient, db: Session) -> None:
    make_user(db, "anna", perms=int(Permission.EDIT_ALL | Permission.READ_ALL))
    make_user(db, "luca")
    _types(db)
    acme = make_customer(db, "Acme srl")
    _login(client, "anna")

    response = client.post(f"/api/v1/companies/{acme.id}/reminders", json=REMINDER)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["text"] == "Richiamare per l'offerta"
    assert (body["creator_user"], body["users"], body["closed"]) == (
        "anna",
        ["anna", "luca"],
        False,
    )
    assert body["reminder_type_text"] == "Meeting"
    stored = db.get(Reminder, body["id"])
    assert stored is not None
    assert (stored.entity_type, stored.id_entity, stored.state) == (ENTITY_CUSTOMER, acme.id, 0)
    # FR-61: the database keeps the legacy reference to the company.
    assert stored.text == "Richiamare per l'offerta - Azienda: Acme srl"
    assert (stored.users, stored.alert) == ("anna,luca", 30)
    assert stored.due_datetime == datetime(2027, 1, 10, 9, 30)
    assert stored.insert_datetime is not None
    events = db.scalars(select(History).where(History.message == "Added reminder")).all()
    assert [(e.id_entity, e.entity_type, e.user) for e in events] == [
        (stored.id, ENTITY_CUSTOMER, "anna")
    ]
    assert client.get(f"/api/v1/companies/{acme.id}").json()["counts"]["reminders"] == 1


def test_fr60_reminder_validation(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/reminders"
    base = {**REMINDER, "users": ["admin"]}
    assert client.post(url, json={**base, "text": "   "}).status_code == 422
    assert client.post(url, json={**base, "users": []}).status_code == 422
    assert client.post(url, json={**base, "alert": -2}).status_code == 422
    assert (
        client.post(url, json={k: v for k, v in base.items() if k != "due_datetime"}).status_code
        == 422
    )

    def code(payload: dict[str, object]) -> str:
        response = client.post(url, json=payload)
        assert response.status_code == 422
        return str(response.json()["detail"]["code"])

    assert code({**base, "reminder_type": 99}) == "invalid_reminder_type"
    assert code({**base, "users": ["admin", "nessuno"]}) == "invalid_users"
    assert code({**base, "text": "x" * 65530}) == "text_too_long"
    # No alert (-1) is a valid choice.
    assert client.post(url, json={**base, "alert": -1}).status_code == 201


def test_fr60_too_many_users(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    names = [f"utente_con_un_nome_lungo_{i:02d}" for i in range(10)]
    for name in names:
        make_user(db, name)
    acme = make_customer(db, "Acme")
    _login(client, "admin")
    response = client.post(
        f"/api/v1/companies/{acme.id}/reminders", json={**REMINDER, "users": names}
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "users_too_long"


def test_fr61_update_reminder_does_not_repeat_the_suffix(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    make_user(db, "luca")
    _types(db)
    acme = make_customer(db, "Acme")
    reminder = _reminder(db, acme.id, "prima - Azienda: Acme", datetime(2026, 1, 1, 9, 0))
    _login(client, "admin")

    url = f"/api/v1/companies/{acme.id}/reminders/{reminder.id}"
    first = client.get(f"/api/v1/companies/{acme.id}/reminders").json()[0]
    response = client.put(url, json={**REMINDER, "text": first["text"]})
    assert response.status_code == 200, response.text
    # The creator does not change.
    assert (response.json()["text"], response.json()["creator_user"]) == ("prima", "luca")
    db.refresh(reminder)
    assert reminder.text == "prima - Azienda: Acme"
    assert (reminder.reminder_type, reminder.alert) == (2, 30)
    events = db.scalars(select(History).where(History.message == "Updated reminder")).all()
    assert [e.id_entity for e in events] == [reminder.id]


def test_fr64_close_and_reopen(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    _types(db)
    acme = make_customer(db, "Acme", assigned_user="anna")
    reminder = _reminder(db, acme.id, "da chiudere", datetime(2026, 1, 1, 9, 0))
    _login(client, "anna")
    url = f"/api/v1/companies/{acme.id}/reminders/{reminder.id}/state"

    response = client.put(url, json={"closed": True})
    assert response.status_code == 200, response.text
    assert (response.json()["closed"], response.json()["reminder_type_text"]) == (True, "Call")
    db.refresh(reminder)
    assert reminder.state == 1
    assert client.get(f"/api/v1/companies/{acme.id}").json()["counts"]["reminders"] == 0

    assert client.put(url, json={"closed": False}).json()["closed"] is False
    db.refresh(reminder)
    assert reminder.state == 0
    events = db.scalars(select(History).where(History.message == "Updated reminder")).all()
    assert len(events) == 2


def test_fr60_reminder_of_another_company_is_404(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    _types(db)
    acme = make_customer(db, "Acme")
    other = make_customer(db, "Altra")
    foreign = _reminder(db, other.id, "non mio", datetime(2026, 1, 1, 9, 0))
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/reminders/{foreign.id}"
    assert client.put(url, json={**REMINDER, "users": ["admin"]}).status_code == 404
    assert client.put(f"{url}/state", json={"closed": True}).status_code == 404
    assert client.delete(url).status_code == 404


def test_fr_auth_02_reminders_need_edit_rights(client: TestClient, db: Session) -> None:
    make_user(db, "reader", perms=int(Permission.READ_ALL))
    make_user(db, "anna")
    make_user(db, "luca")
    _types(db)
    others = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    reminder = _reminder(db, others.id, "promemoria", datetime(2026, 1, 1, 9, 0))

    _login(client, "reader")
    assert client.get(f"/api/v1/companies/{others.id}/reminders").status_code == 200
    assert client.post(f"/api/v1/companies/{others.id}/reminders", json=REMINDER).status_code == 403
    url = f"/api/v1/companies/{others.id}/reminders/{reminder.id}"
    assert client.put(url, json=REMINDER).status_code == 403
    assert client.put(f"{url}/state", json={"closed": True}).status_code == 403

    _login(client, "anna")
    assert client.post(f"/api/v1/companies/{mine.id}/reminders", json=REMINDER).status_code == 201
    assert client.post(f"/api/v1/companies/{others.id}/reminders", json=REMINDER).status_code == 404


def test_fr_auth_03_only_admins_delete_reminders(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    reminder = _reminder(db, acme.id, "da eliminare", datetime(2026, 1, 1, 9, 0))
    url = f"/api/v1/companies/{acme.id}/reminders/{reminder.id}"

    _login(client, "anna")
    assert client.delete(url).status_code == 403

    _login(client, "admin")
    assert client.delete(url).status_code == 204
    assert db.get(Reminder, reminder.id) is None
    events = db.scalars(select(History).where(History.message == "Deleted reminder")).all()
    assert [(e.id_entity, e.entity_type) for e in events] == [(acme.id, ENTITY_CUSTOMER)]


def test_fr_auth_03_assigned_users_delete_reminders_when_the_setting_is_off(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "only_admin_can_delete", False)
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    reminder = _reminder(db, acme.id, "da eliminare", datetime(2026, 1, 1, 9, 0))
    _login(client, "anna")
    url = f"/api/v1/companies/{acme.id}/reminders/{reminder.id}"
    assert client.delete(url).status_code == 204


def test_fr71_reminder_counters_count_open_reminders(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme")
    _reminder(db, acme.id, "aperto", datetime(2026, 1, 1, 9, 0))
    _reminder(db, acme.id, "chiuso", datetime(2026, 1, 1, 9, 0), state=1)
    _login(client, "admin")
    items = client.get("/api/v1/companies").json()["items"]
    assert [i["reminder_count"] for i in items] == [1]
    assert client.get(f"/api/v1/companies/{acme.id}").json()["counts"]["reminders"] == 1


def test_fr_data_07_reminder_keeps_removed_assignees_but_not_added(
    client: TestClient, db: Session
) -> None:
    """Assignees removed from `users` stay on an edited reminder; nobody can newly assign
    them, and at least one assignee must still exist."""
    make_user(db, "admin", admin=True)
    make_user(db, "anna")
    _types(db)
    acme = make_customer(db, "Acme")
    reminder = _reminder(db, acme.id, "Richiamare", datetime(2026, 3, 1, 9, 0), users="ex,anna")
    _login(client, "admin")
    url = f"/api/v1/companies/{acme.id}/reminders/{reminder.id}"

    kept = client.put(url, json={**REMINDER, "users": ["ex", "anna"]})
    assert kept.status_code == 200
    assert kept.json()["users"] == ["ex", "anna"]

    added = client.put(url, json={**REMINDER, "users": ["ex", "anna", "nessuno"]})
    assert added.status_code == 422
    assert added.json()["detail"]["code"] == "invalid_users"

    only_removed = client.put(url, json={**REMINDER, "users": ["ex"]})
    assert only_removed.status_code == 422
    assert only_removed.json()["detail"]["code"] == "invalid_users"
