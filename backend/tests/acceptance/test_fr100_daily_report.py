"""AC-100: the daily activity report (FR-100)."""

from sqlalchemy.orm import Session

from tests.conftest import FakeMailServer
from tests.factories import make_customer, make_note
from tests.jobs.daily_report_helpers import add_event, body, run, set_recipients


def test_fr100_daily_report_lists_activities_by_user(
    db: Session, mail_server: FakeMailServer
) -> None:
    set_recipients(db)
    company = make_customer(db, "Acme")
    note = make_note(db, company)
    add_event(db, "Updated customer", company.id)
    add_event(db, "Added note", note.id)

    report = run(db, mail_server)

    assert report.exit_code == 0
    assert mail_server.recipients == ["boss@example.com"]
    assert mail_server.sent[0]["Subject"] == "Activities daily report"
    assert body(mail_server) == (
        "User: mario\nUpdated customer on CUSTOMER Acme\nAdded note on CUSTOMER Acme\n"
    )


def test_fr100_no_activities_today(db: Session, mail_server: FakeMailServer) -> None:
    set_recipients(db)

    run(db, mail_server)

    assert body(mail_server) == "NO ACTIVITIES TODAY\n"
