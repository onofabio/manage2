"""Rules of the reminder job (specs/001-send-reminders/data-model.md)."""

import logging
from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.jobs import reminders as command
from app.models.base import ENTITY_CONTACT, ENTITY_PROPOSAL
from app.models.contact import Contact
from app.repositories import reminder_notifications as repo
from app.services import reminder_notifications as job
from tests.conftest import FakeMailServer
from tests.factories import make_due_reminder, make_proposal, make_user
from tests.jobs.helpers import DUE, NOTIFY, run, settings, setup


def _due(
    now: datetime,
    *,
    due: datetime = DUE,
    alert: int = 30,
    state: int = 0,
    saved: datetime | None = None,
    notified: datetime | None = None,
    start: datetime | None = None,
) -> bool:
    return job.is_due(
        now=now,
        start=start,
        due=due,
        alert=alert,
        state=state,
        last_update=saved,
        notified_at=notified,
    )


def test_fr63_due_window() -> None:
    assert not _due(NOTIFY - timedelta(seconds=1))
    assert _due(NOTIFY)
    assert _due(NOTIFY + timedelta(hours=24))
    assert not _due(NOTIFY + timedelta(hours=24, seconds=1))


def test_fr63_saved_late() -> None:
    saved = NOTIFY + timedelta(minutes=10)  # before the due time
    assert _due(saved, saved=saved)
    after_due = DUE + timedelta(minutes=10)
    assert not _due(after_due, saved=after_due)
    # A week of notice, saved five days before: the notification time is two days ago.
    saved = DUE - timedelta(days=5)
    assert _due(saved, alert=7 * 24 * 60, saved=saved)


def test_fr63_nothing_before_activation() -> None:
    assert not _due(NOTIFY, start=NOTIFY + timedelta(seconds=1))
    assert _due(NOTIFY, start=NOTIFY)


def test_fr63_notified_at_before_the_notification_time_is_due_again() -> None:
    assert _due(NOTIFY, notified=NOTIFY - timedelta(days=1))
    assert not _due(NOTIFY, notified=NOTIFY)


def test_fr63_daylight_saving_skipped_hour_is_sent_at_the_next_run() -> None:
    due = datetime(2026, 3, 29, 2, 30)  # this local time does not exist
    assert _due(datetime(2026, 3, 29, 3, 0), due=due, alert=0)


def test_fr63_huge_notice_does_not_stop_the_others(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE, alert=2_000_000_000)
    make_due_reminder(db, company.id, DUE, users="anna")

    report = run(db, mail_server)

    assert mail_server.recipients == ["anna@example.com"]
    assert report.failed == 1


def test_fr63_invalid_recipients_are_skipped(
    db: Session, mail_server: FakeMailServer, caplog: pytest.LogCaptureFixture
) -> None:
    company = setup(db)
    make_user(db, "senza").email = ""
    make_user(db, "storta").email = "non-un-indirizzo"
    db.flush()
    make_due_reminder(db, company.id, DUE, users="anna,anna,rimosso,senza,storta")

    with caplog.at_level(logging.INFO):
        report = run(db, mail_server)

    assert mail_server.recipients == ["anna@example.com"]
    assert report.skipped == 3
    for reason in ("user_not_found", "no_email", "invalid_email"):
        assert reason in caplog.text


def test_fr63_no_valid_recipient_leaves_the_field_empty(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE, users="rimosso")

    run(db, mail_server)

    db.refresh(reminder)
    assert reminder.notified_at is None
    assert mail_server.connections == 0


def test_fr63_contacts_and_proposals(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    contact = Contact(id_customer=company.id, first_name="Mario", last_name="Rossi")
    db.add(contact)
    db.flush()
    proposal = make_proposal(db, company)
    make_due_reminder(db, contact.id, DUE, users="anna", entity_type=ENTITY_CONTACT)
    make_due_reminder(db, proposal.id, DUE, users="anna", entity_type=ENTITY_PROPOSAL)

    run(db, mail_server)

    subjects = sorted(str(m["Subject"]) for m in mail_server.sent)
    assert subjects == [
        "Promemoria: Contatto: Mario Rossi (Acme)",
        f"Promemoria: Preventivo {proposal.id} (Acme)",
    ]


def test_fr63_missing_entity_sends_nothing(db: Session, mail_server: FakeMailServer) -> None:
    setup(db)
    reminder = make_due_reminder(db, 999_999, DUE)

    report = run(db, mail_server)

    assert mail_server.sent == []
    assert report.skipped == 1
    db.refresh(reminder)
    assert reminder.notified_at is None


def test_fr63_claim_succeeds_once_and_keeps_last_update(db: Session) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)
    saved = reminder.last_update_datetime

    def claim() -> bool:
        return repo.claim(db, reminder.id, due=DUE, alert=30, moment=NOTIFY, now=NOTIFY)

    assert claim()
    assert not claim()
    db.refresh(reminder)
    assert reminder.last_update_datetime == saved


def test_fr63_claim_fails_if_the_reminder_changed(db: Session) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)
    moved = DUE + timedelta(days=1)

    assert not repo.claim(db, reminder.id, due=moved, alert=30, moment=NOTIFY, now=NOTIFY)


def test_fr63_all_failed_restores_the_field_and_retries(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    earlier = NOTIFY - timedelta(days=30)
    reminder = make_due_reminder(db, company.id, DUE, notified_at=earlier)
    mail_server.rejected = {"anna@example.com", "luca@example.com"}

    assert run(db, mail_server).exit_code == 1
    db.refresh(reminder)
    assert reminder.notified_at == earlier

    mail_server.rejected = set()
    run(db, mail_server, NOTIFY + timedelta(minutes=1))
    assert len(mail_server.sent) == 2


def test_fr63_partial_success_is_not_retried(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE)
    mail_server.rejected = {"luca@example.com"}

    report = run(db, mail_server)
    mail_server.rejected = set()
    run(db, mail_server, NOTIFY + timedelta(minutes=1))

    assert (report.sent, report.failed) == (1, 1)
    assert mail_server.recipients == ["anna@example.com"]


@pytest.mark.parametrize("unreachable", [True, False])
def test_fr63_last_attempt_is_logged_as_abandoned(
    db: Session,
    mail_server: FakeMailServer,
    caplog: pytest.LogCaptureFixture,
    unreachable: bool,
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE)
    mail_server.unreachable = unreachable
    mail_server.rejected = {"anna@example.com", "luca@example.com"}

    with caplog.at_level(logging.INFO):
        run(db, mail_server, NOTIFY)
        assert "abandoned reminder=" not in caplog.text
        run(db, mail_server, NOTIFY + timedelta(hours=24))

    assert "abandoned reminder=" in caplog.text


def test_fr63_dry_run_needs_no_configuration(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE)
    bare = settings(
        reminders_enabled=False, reminders_start_at=None, smtp_host="", reminder_from_email=""
    )

    report = run(db, mail_server, dry_run=True, config=bare)

    assert len(report.planned) == 2
    assert mail_server.connections == 0


@pytest.mark.parametrize(
    "missing",
    [
        {"reminders_enabled": False},
        {"reminders_start_at": None},
        {"smtp_host": ""},
        {"reminder_from_email": ""},
        {"reminder_from_email": "non-valida"},
    ],
)
def test_fr63_missing_configuration_exits_2_and_writes_nothing(
    db: Session, mail_server: FakeMailServer, missing: dict[str, object]
) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)

    report = run(db, mail_server, config=settings(**missing))

    assert report.exit_code == 2
    assert mail_server.connections == 0
    db.refresh(reminder)
    assert reminder.notified_at is None


def test_fr63_empty_start_variable_means_not_set() -> None:
    assert settings(reminders_start_at="").reminders_start_at is None


def test_fr63_command_rejects_unknown_arguments() -> None:
    with pytest.raises(SystemExit):
        command.main(["--send-everything"])


def test_fr63_abandonment_is_logged_even_if_another_row_failed(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE, alert=2_000_000_000)
    make_due_reminder(db, company.id, DUE)
    mail_server.unreachable = True

    report = run(db, mail_server, NOTIFY + timedelta(hours=24))

    assert report.abandoned == 1
