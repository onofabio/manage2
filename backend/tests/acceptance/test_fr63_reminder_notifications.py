"""AC-62/63 (notification part) and AC-63b: reminder emails (FR-63)."""

from datetime import timedelta

from sqlalchemy.orm import Session

from tests.conftest import FakeMailServer
from tests.factories import make_due_reminder
from tests.jobs.helpers import DUE, NOTIFY, run, setup

BOTH = ["anna@example.com", "luca@example.com"]


def test_ac63_each_assignee_gets_one_email_at_the_notification_time(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)

    run(db, mail_server, NOTIFY - timedelta(minutes=1))
    assert mail_server.sent == []

    run(db, mail_server, NOTIFY)
    run(db, mail_server, NOTIFY + timedelta(minutes=1))

    assert mail_server.recipients == BOTH
    db.refresh(reminder)
    assert reminder.notified_at == NOTIFY


def test_ac63_notice_at_due_time(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE, alert=0)

    run(db, mail_server, DUE)

    assert mail_server.recipients == BOTH


def test_ac63b_closed_no_notice_and_already_notified_send_nothing(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE, state=1)
    make_due_reminder(db, company.id, DUE, alert=-1)
    make_due_reminder(db, company.id, DUE, notified_at=NOTIFY)

    run(db, mail_server, DUE)

    assert mail_server.sent == []


def test_fr63_a_postponed_reminder_is_notified_again(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)
    run(db, mail_server, NOTIFY)

    reminder.due_datetime = DUE + timedelta(days=1)
    db.flush()
    run(db, mail_server, NOTIFY + timedelta(days=1))

    assert len(mail_server.sent) == 4


def test_ac63b_email_leaves_when_the_server_comes_back(
    db: Session, mail_server: FakeMailServer
) -> None:
    company = setup(db)
    make_due_reminder(db, company.id, DUE)
    mail_server.unreachable = True
    assert run(db, mail_server, NOTIFY).exit_code == 1

    mail_server.unreachable = False
    run(db, mail_server, NOTIFY + timedelta(hours=23))
    run(db, mail_server, NOTIFY + timedelta(hours=23, minutes=1))

    assert mail_server.recipients == BOTH


def test_ac63b_dry_run_sends_and_writes_nothing(db: Session, mail_server: FakeMailServer) -> None:
    company = setup(db)
    reminder = make_due_reminder(db, company.id, DUE)

    report = run(db, mail_server, NOTIFY, dry_run=True)

    assert report.planned == [(reminder.id, "anna"), (reminder.id, "luca")]
    assert mail_server.connections == 0
    db.refresh(reminder)
    assert reminder.notified_at is None
    run(db, mail_server, NOTIFY)
    assert mail_server.recipients == BOTH
