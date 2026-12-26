"""Send the reminder emails that are due (FR-63). Run every minute by a systemd timer.

uv run python -m app.jobs.reminders [--dry-run]

Exit codes: 0 done, 1 something could not be sent, 2 configuration missing or sending disabled.
"""

import argparse
import logging
import sys

from pydantic import ValidationError

from app.core.clock import now_local
from app.core.config import get_settings
from app.core.db import get_session_factory
from app.services import mail, reminder_notifications

log = logging.getLogger("app.jobs.reminders")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.jobs.reminders")
    parser.add_argument(
        "--dry-run", action="store_true", help="list what would be sent; send and write nothing"
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)

    try:
        settings = get_settings()
    except ValidationError as exc:
        # The full error would print the values, secrets included.
        fields = ", ".join(str(error["loc"][0]).upper() for error in exc.errors())
        log.error("invalid configuration: %s", fields)
        return 2

    with get_session_factory()() as db:
        report = reminder_notifications.run(
            db,
            settings,
            now=now_local(),
            connect=lambda: mail.smtp_connection(settings),
            dry_run=args.dry_run,
        )
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
