"""Tests run against a real MySQL/MariaDB server (see backend/CLAUDE.md).

The test database URL is TEST_DATABASE_URL, or DATABASE_URL from backend/.env with the
database name replaced by manage2_test. Alembic drops and recreates the legacy schema in
that database at the start of the session; every test runs in a transaction that is
rolled back at the end. Never point it at a database with real data.
"""

import os
import smtplib
from collections.abc import Iterator
from contextlib import contextmanager
from email.message import EmailMessage
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import make_url


def _test_database_url() -> str:
    if url := os.environ.get("TEST_DATABASE_URL"):
        return url
    env = dotenv_values(Path(__file__).resolve().parent.parent / ".env")
    if url := env.get("TEST_DATABASE_URL"):
        return url
    base = os.environ.get("DATABASE_URL") or env.get("DATABASE_URL")
    if not base:
        raise RuntimeError("Set TEST_DATABASE_URL or DATABASE_URL (backend/.env) to run the tests")
    return make_url(base).set(database="manage2_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()
if make_url(TEST_DATABASE_URL).database != "manage2_test" and not os.environ.get(
    "ALLOW_ANY_TEST_DB"
):
    raise RuntimeError("The test database must be named manage2_test: it is emptied by the tests")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-use-0123456789")
os.environ["COOKIE_SECURE"] = "false"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Connection, create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.db import get_db  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture(scope="session")
def connection() -> Iterator[Connection]:
    engine = create_engine(TEST_DATABASE_URL)
    cfg = Config("alembic.ini")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        yield conn
    engine.dispose()


@pytest.fixture
def db(connection: Connection) -> Iterator[Session]:
    if connection.in_transaction():
        connection.rollback()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c


class FakeMailServer:
    """Stands for the SMTP server: no test ever opens a real connection."""

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []
        self.unreachable = False
        self.rejected: set[str] = set()
        self.connections = 0

    @contextmanager
    def connect(self) -> Iterator["FakeMailServer"]:
        if self.unreachable:
            raise ConnectionRefusedError("unreachable")
        self.connections += 1
        yield self

    def send_message(self, message: EmailMessage) -> None:
        if message["To"] in self.rejected:
            raise smtplib.SMTPRecipientsRefused({message["To"]: (550, b"rejected")})
        self.sent.append(message)

    @property
    def recipients(self) -> list[str]:
        return sorted(str(m["To"]) for m in self.sent)


@pytest.fixture
def mail_server() -> FakeMailServer:
    return FakeMailServer()
