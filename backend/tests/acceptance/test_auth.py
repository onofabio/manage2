"""FR-01, FR-02, FR-03: login, logout and protected endpoints, on the legacy `users` table."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User

PASSWORD = "correct-horse-battery"


def _create_user(db: Session, username: str = "mario") -> User:
    user = User(
        username=username,
        email=f"{username}@example.com",
        password=hash_password(PASSWORD),
        administrator=0,
        superadmin=0,
        perms=1,
    )
    db.add(user)
    db.flush()
    return user


def test_hash_matches_legacy_password_format() -> None:
    """Passwords written by the legacy app (MySQL/MariaDB PASSWORD()) must keep working.

    Known value of PASSWORD('password'). Compared with a constant because MySQL 8+ (used in
    development) no longer has the PASSWORD() function, while MariaDB (production) does.
    """
    legacy_hash = "*2470C0C06DEE42FD1618BB99005ADCA2EC9D1E19"
    assert hash_password("password") == legacy_hash
    assert verify_password("password", legacy_hash)
    assert verify_password("password", legacy_hash.lower())
    assert not verify_password("wrong", legacy_hash)


def test_fr01_login_sets_session_cookie_and_locale(client: TestClient, db: Session) -> None:
    _create_user(db)
    response = client.post(
        "/api/v1/auth/login", json={"username": "mario", "password": PASSWORD, "locale": "en"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "mario"
    assert response.json()["locale"] == "en"
    assert "manage2_session" in response.cookies
    assert client.get("/api/v1/auth/me").json()["locale"] == "en"


def test_fr01_wrong_password_is_rejected(client: TestClient, db: Session) -> None:
    _create_user(db)
    response = client.post("/api/v1/auth/login", json={"username": "mario", "password": "wrong"})
    assert response.status_code == 401


def test_fr03_me_requires_session(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401


def test_fr02_logout_ends_session(client: TestClient, db: Session) -> None:
    _create_user(db)
    client.post("/api/v1/auth/login", json={"username": "mario", "password": PASSWORD})
    assert client.get("/api/v1/auth/me").status_code == 200
    client.post("/api/v1/auth/logout")
    assert client.get("/api/v1/auth/me").status_code == 401
