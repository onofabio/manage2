"""FR-97 / AC-97: users page, for administrators only, on the table shared with the legacy app."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Permission
from app.core.security import hash_password
from app.models.history import History
from app.models.user import User
from tests.factories import PASSWORD, make_customer, make_note, make_reminder, make_user

URL = "/api/v1/users"
NEW_PASSWORD = "una nuova password"


def _login(client: TestClient, username: str, password: str = PASSWORD) -> int:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    return response.status_code


def _body(**values: Any) -> dict[str, Any]:
    return {"email": "luca@example.com", "is_administrator": False, "perms": 0, **values}


@pytest.fixture
def admin(client: TestClient, db: Session) -> User:
    user = make_user(db, "admin", admin=True)
    assert _login(client, "admin") == 200
    return user


def _messages(db: Session) -> list[tuple[str, str]]:
    rows = db.scalars(select(History).order_by(History.id)).all()
    return [(row.entity_type, row.message) for row in rows]


def test_ac97_only_administrators(client: TestClient, db: Session) -> None:
    anna = make_user(db, "anna", perms=int(Permission.READ_ALL | Permission.EDIT_ALL))
    anna.superadmin = 1
    db.flush()
    url = f"{URL}/{anna.id}"
    assert client.get(URL).status_code == 401
    _login(client, "anna")
    assert client.get(URL).status_code == 403
    assert client.post(URL, json=_body(username="x", password=NEW_PASSWORD)).status_code == 403
    assert client.put(url, json=_body(is_administrator=True)).status_code == 403
    assert client.get(f"{url}/deletion-summary").status_code == 403
    assert client.delete(url).status_code == 403


def test_fr97_list_search_filter_and_sort(client: TestClient, db: Session, admin: User) -> None:
    make_user(db, "luca")
    make_user(db, "anna", perms=127)  # with the bits of the legacy-only features

    def names(**params: Any) -> list[str]:
        return [item["username"] for item in client.get(URL, params=params).json()["items"]]

    page = client.get(URL).json()
    assert page["total"] == 3
    assert [item["username"] for item in page["items"]] == ["admin", "anna", "luca"]
    assert page["items"][1] == {
        "id": page["items"][1]["id"],
        "username": "anna",
        "email": "anna@example.com",
        "is_administrator": False,
        "is_superadmin": False,
        "perms": 11,
        "can_delete": True,
    }
    assert page["items"][0]["can_delete"] is False  # the current user
    assert names(search="LUCA@") == ["luca"]
    assert names(search="_") == []
    assert names(administrator=True) == ["admin"]
    assert names(administrator=False) == ["anna", "luca"]
    assert names(sort="role", direction="desc") == ["admin", "anna", "luca"]
    assert names(direction="desc", page=2, page_size=2) == ["admin"]


def test_ac97_a_new_user_can_enter_and_has_the_chosen_permissions(
    client: TestClient, db: Session, admin: User
) -> None:
    response = client.post(
        URL, json=_body(username=" luca ", password=NEW_PASSWORD, perms=1 | 8 | 64)
    )
    assert response.status_code == 201
    assert response.json()["username"] == "luca"
    user = db.scalars(select(User).where(User.username == "luca")).one()
    # Format of the legacy login; bits out of scope cannot be set from here.
    assert user.password == hash_password(NEW_PASSWORD)
    assert (user.perms, user.administrator, user.superadmin) == (9, 0, 0)
    assert _messages(db) == [("USER", "Added user: luca")]
    assert _login(client, "luca", NEW_PASSWORD) == 200


@pytest.mark.parametrize(
    ("values", "status", "code"),
    [
        ({"username": "ADMIN"}, 409, "username_exists"),
        ({"username": ""}, 422, "invalid_username"),
        ({"username": "a,b"}, 422, "invalid_username"),
        ({"username": "due parole"}, 422, "invalid_username"),
        ({"username": "o'neil"}, 422, "invalid_username"),
        ({"username": "x" * 51}, 422, "invalid_username"),
        ({"email": "non-valida"}, 422, "invalid_email"),
        ({"email": "è@example.com"}, 422, "invalid_email"),
        ({"password": ""}, 422, "password_too_short"),
        ({"password": "x" * 9}, 422, "password_too_short"),
        ({"password": "con\\barra-rovesciata"}, 422, "password_backslash"),
    ],
)
def test_fr97_invalid_data_is_rejected(
    client: TestClient, db: Session, admin: User, values: dict[str, str], status: int, code: str
) -> None:
    body = _body(username="luca", password=NEW_PASSWORD) | values
    response = client.post(URL, json=body)
    assert (response.status_code, response.json()["detail"]["code"]) == (status, code)
    assert db.scalars(select(User.username)).all() == ["admin"]


def test_fr97_update_keeps_username_password_and_legacy_permissions(
    client: TestClient, db: Session, admin: User
) -> None:
    luca = make_user(db, "luca", perms=4 | 64 | 1)
    before = luca.password
    body = _body(username="altro", email="nuova@example.com", perms=2)
    response = client.put(f"{URL}/{luca.id}", json=body)
    assert response.status_code == 200
    assert response.json()["perms"] == 2
    db.refresh(luca)
    assert (luca.username, luca.email, luca.perms) == ("luca", "nuova@example.com", 4 | 64 | 2)
    assert luca.password == before
    assert _messages(db) == [("USER", "Updated user: luca")]
    assert client.put(f"{URL}/999999", json=body).status_code == 404


def test_fr97_an_odd_legacy_email_does_not_block_other_changes(
    client: TestClient, db: Session, admin: User
) -> None:
    luca = make_user(db, "luca")
    luca.email = "a@example.com, b@example.com"
    db.flush()
    url = f"{URL}/{luca.id}"
    assert client.put(url, json=_body(email=luca.email, perms=1)).status_code == 200
    assert client.put(url, json=_body(email="a@example.com, c")).status_code == 422
    assert client.put(url, json=_body(email="")).json()["email"] == ""


def test_ac97_a_new_password_closes_the_open_sessions(
    client: TestClient, db: Session, admin: User
) -> None:
    luca = make_user(db, "luca")
    url = f"{URL}/{luca.id}"
    _login(client, "luca")
    luca_session = client.cookies["manage2_session"]
    _login(client, "admin")
    admin_session = client.cookies["manage2_session"]

    def me(session: str) -> int:
        client.cookies.clear()
        client.cookies.set("manage2_session", session)
        return client.get("/api/v1/auth/me").status_code

    assert client.put(url, json=_body(perms=1)).status_code == 200
    assert me(luca_session) == 200  # other changes do not touch the session
    client.cookies.clear()
    client.cookies.set("manage2_session", admin_session)
    assert client.put(url, json=_body(password=NEW_PASSWORD)).status_code == 200
    assert ("USER", "Changed password of user: luca") in _messages(db)
    assert me(luca_session) == 401
    assert _login(client, "luca") == 401
    assert _login(client, "luca", NEW_PASSWORD) == 200


def test_fr97_changing_your_own_password_does_not_log_you_out(
    client: TestClient, db: Session, admin: User
) -> None:
    old = client.cookies["manage2_session"]
    body = _body(is_administrator=True, password=NEW_PASSWORD)
    assert client.put(f"{URL}/{admin.id}", json=body).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200
    client.cookies.clear()
    client.cookies.set("manage2_session", old)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_ac97_you_cannot_delete_or_demote_yourself(
    client: TestClient, db: Session, admin: User
) -> None:
    url = f"{URL}/{admin.id}"
    for response, code in (
        (client.delete(url), "cannot_delete_self"),
        (client.get(f"{url}/deletion-summary"), "cannot_delete_self"),
        (client.put(url, json=_body()), "cannot_demote_self"),
    ):
        assert (response.status_code, response.json()["detail"]["code"]) == (409, code)
    db.refresh(admin)
    assert admin.is_administrator


def test_fr97_demoting_an_administrator_also_removes_the_super_administrator_flag(
    client: TestClient, db: Session, admin: User
) -> None:
    boss = make_user(db, "boss", admin=True)
    boss.superadmin = 1
    db.flush()
    url = f"{URL}/{boss.id}"
    assert client.put(url, json=_body(is_administrator=True)).json()["is_superadmin"] is True
    assert client.put(url, json=_body()).json()["is_superadmin"] is False


def test_ac97_delete_keeps_assignments_notes_and_history(
    client: TestClient, db: Session, admin: User
) -> None:
    luca = make_user(db, "luca")
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna,luca")
    make_customer(db, "Altra", assigned_user="gianluca")
    note = make_note(db, acme)
    note.user = "luca"
    for users, state in (
        ("Luca", 0),  # nobody else
        ("luca,ex.utente", 0),  # only a removed user
        ("anna, luca", 0),
        ("luca", 1),  # closed
        ("anna", 0),
    ):
        reminder = make_reminder(db, acme)
        reminder.users, reminder.state = users, state
    db.flush()
    url = f"{URL}/{luca.id}"

    assert client.get(f"{url}/deletion-summary").json() == {
        "companies": 1,
        "open_reminders": 3,
        "unattended_reminders": 2,
    }
    assert db.get(User, luca.id) is not None
    assert client.delete(url).status_code == 204
    assert client.delete(url).status_code == 404
    db.expire_all()
    assert (acme.assigned_user, note.user) == ("anna,luca", "luca")
    assert _messages(db) == [("USER", "Deleted user: luca")]
    assert _login(client, "luca") == 401
    _login(client, "admin")
    assert "luca" in client.get("/api/v1/companies/filters").json()["former_users"]
