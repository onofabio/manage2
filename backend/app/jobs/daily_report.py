"""Send the daily activity report (FR-100). Started once a day by a systemd timer.

uv run python -m app.jobs.daily_report [--dry-run]

Every run sends the activities of today up to now: nothing records that it was already sent.
Exit codes: 0 done, 1 something could not be sent, 2 configuration missing or sending disabled.
"""

import argparse
import logging
import sys

from pydantic import ValidationError

from app.core.clock import now_local
from app.core.config import get_settings
from app.core.db import get_session_factory
from app.services import daily_report, mail

log = logging.getLogger("app.jobs.daily_report")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.jobs.daily_report")
    parser.add_argument(
        "--dry-run", action="store_true", help="print recipients and text; send nothing"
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
        report = daily_report.run(
            db,
            settings,
            now=now_local(),
            connect=lambda: mail.smtp_connection(settings),
            dry_run=args.dry_run,
        )
    if report.preview:
        print(report.preview)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
