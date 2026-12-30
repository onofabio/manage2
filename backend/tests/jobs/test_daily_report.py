"""Content, delivery and configuration of the daily report job (FR-100)."""

import logging
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import Connection, event
from sqlalchemy.orm import Session

from app.jobs import daily_report as command
from tests.conftest import FakeMailServer
from tests.factories import make_customer, make_note, make_proposal, make_reminder
from tests.jobs.daily_report_helpers import (
    MORNING,
    NOW,
    add_event,
    body,
    make_contact,
    run,
    set_recipients,
    settings,
)


@pytest.fixture
def writes(connection: Connection) -> Iterator[list[str]]:
    """SQL statements that change data, from the moment the list is cleared."""
    found: list[str] = []

    def record(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        if statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
            found.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    yield found
    event.remove(connection, "before_cursor_execute", record)


def _lines(db: Session, server: FakeMailServer) -> list[str]:
    run(db, server)
    return body(server).splitlines()[1:]  # without "User: ..."


def test_fr100_references(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db)
    company = make_customer(db, "Acme")
    contact = make_contact(db, "Ada", "Rossi", "Beta")
    lonely = make_contact(db, "Ugo", "Bianchi")
    proposal = make_proposal(db, company)
    reminder = make_reminder(db, company)
    note = make_note(db, company)
    add_event(db, "Updated reminder", reminder.id)
    add_event(db, "Updated note", note.id)
    add_event(db, "Deleted note", company.id)
    add_event(db, "Deleted reminder", company.id)
    add_event(db, "Updated contact", contact.id, "CONTACT")
    add_event(db, "Added contact", lonely.id, "CONTACT")
    add_event(db, "Added proposal", proposal.id, "PROPOSAL")
    add_event(db, "Added user: eva", 7, "USER")
    add_event(db, "Updated customer", 999999)
    add_event(db, "Added note", 999998)

    assert _lines(db, mail_server) == [
        "Updated reminder on CUSTOMER Acme",
        "Updated note on CUSTOMER Acme",
        "Deleted note on CUSTOMER Acme",
        "Deleted reminder on CUSTOMER Acme",
        "Updated contact on CONTACT Ada Rossi (Beta)",
        "Added contact on CONTACT Ugo Bianchi",
        f"Added proposal on PROPOSAL {proposal.id} (Acme)",
        "Added user: eva on USER 7",
        "Updated customer on CUSTOMER 999999",
        "Added note on CUSTOMER 999998",
    ]


def test_fr100_users_are_sorted_and_deleted_users_are_kept(
    db: Session, mail_server: FakeMailServer
) -> None:
    set_recipients(db)
    company = make_customer(db, "Acme")
    for user in ("zoe", "Bruno", "anna", "bruno"):  # none of them is in `users`
        add_event(db, "Updated customer", company.id, user=user)

    run(db, mail_server)

    line = "Updated customer on CUSTOMER Acme\n"
    assert body(mail_server) == (
        f"User: anna\n{line}\nUser: Bruno\n{line}{line}\nUser: zoe\n{line}"
    )


def test_fr100_only_today_until_now(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db)
    company = make_customer(db, "Acme")
    midnight = MORNING.replace(hour=0)
    add_event(db, "yesterday", company.id, at=midnight - timedelta(seconds=1))
    add_event(db, "later", company.id, at=NOW + timedelta(seconds=1))
    add_event(db, "last", company.id, at=NOW)
    add_event(db, "first", company.id, at=midnight)

    assert _lines(db, mail_server) == ["first on CUSTOMER Acme", "last on CUSTOMER Acme"]


def test_fr100_one_line_per_event(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db)
    company = make_customer(db, "Acme\r\nBcc: x@example.com")
    add_event(db, "Updated\ncustomer", company.id)

    assert _lines(db, mail_server) == ["Updated customer on CUSTOMER Acme Bcc: x@example.com"]
    assert mail_server.sent[0]["Bcc"] is None


def test_fr100_the_job_writes_nothing(
    db: Session, mail_server: FakeMailServer, writes: list[str]
) -> None:
    set_recipients(db)
    add_event(db, "Updated customer", make_customer(db, "Acme").id)
    writes.clear()

    run(db, mail_server)
    run(db, mail_server)  # started by hand again: it sends again

    assert writes == []
    assert len(mail_server.sent) == 2


def test_fr100_one_message_per_recipient(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db, "a@example.com,b@example.com")

    report = run(db, mail_server)

    assert mail_server.recipients == ["a@example.com", "b@example.com"]
    assert (report.sent, report.failed, mail_server.connections) == (2, 0, 1)


@pytest.mark.parametrize("bad", ["b@example.com", "non-un-indirizzo"])
def test_fr100_a_bad_recipient_does_not_stop_the_others(
    db: Session, mail_server: FakeMailServer, bad: str
) -> None:
    set_recipients(db, f"{bad},a@example.com")
    mail_server.rejected = {"b@example.com"}

    report = run(db, mail_server)

    assert mail_server.recipients == ["a@example.com"]
    assert (report.sent, report.failed, report.exit_code) == (1, 1, 1)


def test_fr100_unreachable_server(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db)
    mail_server.unreachable = True

    report = run(db, mail_server)

    assert (report.sent, report.failed, report.exit_code) == (0, 1, 1)


@pytest.mark.parametrize(
    ("recipients", "values"),
    [
        ("", {}),
        ("a@example.com", {"daily_report_enabled": False}),
        ("a@example.com", {"smtp_host": ""}),
        ("a@example.com", {"reminder_from_email": ""}),
    ],
)
def test_fr100_missing_configuration_exits_2(
    db: Session, mail_server: FakeMailServer, recipients: str, values: dict[str, Any]
) -> None:
    set_recipients(db, recipients)

    report = run(db, mail_server, config=settings(**values))

    assert report.exit_code == 2
    assert mail_server.connections == 0


def test_fr100_dry_run_sends_nothing_even_if_disabled(
    db: Session, mail_server: FakeMailServer
) -> None:
    set_recipients(db, "a@example.com")

    report = run(db, mail_server, dry_run=True, config=settings(daily_report_enabled=False))

    assert report.preview == (
        "To: a@example.com\nSubject: Activities daily report\n\nNO ACTIVITIES TODAY"
    )
    assert (report.exit_code, mail_server.connections) == (0, 0)


def test_fr100_log_has_no_password_address_or_text(
    db: Session, mail_server: FakeMailServer, caplog: pytest.LogCaptureFixture
) -> None:
    set_recipients(db, "a@example.com,b@example.com")
    add_event(db, "testo-riservato", make_customer(db, "Azienda-riservata").id)
    mail_server.rejected = {"b@example.com"}

    with caplog.at_level(logging.DEBUG, logger="app"):
        run(db, mail_server, config=settings(smtp_password="password-segreta"))

    log = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("app"))
    assert "sent=1 failed=1" in log
    for secret in ("password-segreta", "riservat", "@example.com"):
        assert secret not in log


def test_fr100_invalid_configuration_does_not_print_values(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken() -> Any:
        return settings(smtp_port="password-segreta")

    monkeypatch.setattr(command, "get_settings", broken)

    assert command.main([]) == 2
    assert "password-segreta" not in capsys.readouterr().out


def test_fr100_command_prints_the_preview(
    monkeypatch: pytest.MonkeyPatch, db: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    set_recipients(db, "a@example.com")
    monkeypatch.setattr(command, "get_settings", settings)
    monkeypatch.setattr(command, "get_session_factory", lambda: lambda: db)
    monkeypatch.setattr(command, "now_local", lambda: datetime(2026, 3, 10, 12, 0))

    assert command.main(["--dry-run"]) == 0
    assert "NO ACTIVITIES TODAY" in capsys.readouterr().out
