"""Content of the reminder email and of the job log (FR-006 and FR-011 of the feature)."""

import logging
from email.message import EmailMessage

import pytest
from sqlalchemy.orm import Session

from tests.conftest import FakeMailServer
from tests.factories import make_due_reminder
from tests.jobs.helpers import DUE, run, settings, setup


def _part(message: EmailMessage, kind: str) -> str:
    body = message.get_body(preferencelist=(kind,))
    assert body is not None
    return str(body.get_content())


def test_fr63_email_content(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    make_due_reminder(
        db, company.id, DUE, users="anna", text="Sentire <b>Rossi</b> - Azienda: Acme"
    )

    run(db, mail_server)

    message = mail_server.sent[0]
    assert message["Subject"] == "Promemoria: Azienda: Acme"
    assert message["From"] == '"Manage 2.0" <crm@example.com>'
    plain = _part(message, "plain")
    for expected in ("Azienda: Acme", "Telefonata", "10/03/2026 10:00", "Sentire <b>Rossi</b>"):
        assert expected in plain
    assert plain.count("Azienda: Acme") == 1  # the legacy suffix is not repeated
    html = _part(message, "html")
    assert "Sentire &lt;b&gt;Rossi&lt;/b&gt;" in html
    assert "<b>Rossi</b>" not in html


def test_fr63_subject_is_a_single_line(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    company.company = "Acme\r\nBcc: altri@example.com"
    make_due_reminder(db, company.id, DUE, users="anna")

    run(db, mail_server)

    message = mail_server.sent[0]
    assert message["Subject"] == "Promemoria: Azienda: Acme Bcc: altri@example.com"
    assert message["Bcc"] is None


def test_fr63_log_has_no_password_text_or_address(
    db: Session, mail_server: FakeMailServer, caplog: pytest.LogCaptureFixture
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE, text="testo-riservato")
    mail_server.rejected = {"luca@example.com"}
    config = settings(smtp_username="crm", smtp_password="password-segreta")

    with caplog.at_level(logging.DEBUG, logger="app"):
        run(db, mail_server, config=config)

    log = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("app"))
    assert "sent" in log and "failed" in log
    for secret in ("password-segreta", "testo-riservato", "@example.com"):
        assert secret not in log
