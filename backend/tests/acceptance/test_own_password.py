"""FR-05 / AC-05: every user can change their own password."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.history import History
from tests.factories import PASSWORD, make_user

URL = "/api/v1/auth/password"
NEW_PASSWORD = "una nuova password"


def _login(client: TestClient, password: str = PASSWORD) -> int:
    body = {"username": "luca", "password": password}
    return client.post("/api/v1/auth/login", json=body).status_code


def test_ac05_a_user_without_permissions_changes_their_password(
    client: TestClient, db: Session
) -> None:
    luca, anna = make_user(db, "luca"), make_user(db, "anna")
    others = anna.password
    _login(client)
    old_session = client.cookies["manage2_session"]
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    assert client.put(URL, json=body).status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 200  # still in
    db.refresh(anna)
    assert anna.password == others
    event = db.scalars(select(History)).one()
    assert (event.message, event.user, event.id_entity) == (
        "Changed password of user: luca",
        "luca",
        luca.id,
    )

    client.cookies.clear()
    client.cookies.set("manage2_session", old_session)
    assert client.get("/api/v1/auth/me").status_code == 401  # the other devices are out
    client.cookies.clear()
    assert _login(client) == 401
    assert _login(client, NEW_PASSWORD) == 200


@pytest.mark.parametrize(
    ("current", "new", "code"),
    [
        ("sbagliata", NEW_PASSWORD, "wrong_current_password"),
        ("", NEW_PASSWORD, "wrong_current_password"),
        (PASSWORD, PASSWORD, "password_unchanged"),
        (PASSWORD, "corta", "password_too_short"),
        (PASSWORD, "con\\barra-rovesciata", "password_backslash"),
    ],
)
def test_ac05_rejected_changes_leave_the_password(
    client: TestClient, db: Session, current: str, new: str, code: str
) -> None:
    make_user(db, "luca")
    _login(client)
    response = client.put(URL, json={"current_password": current, "new_password": new})
    assert (response.status_code, response.json()["detail"]["code"]) == (422, code)
    assert _login(client) == 200


def test_fr05_needs_a_session(client: TestClient) -> None:
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    assert client.put(URL, json=body).status_code == 401
