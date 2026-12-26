"""Column types that cope with values found in the legacy database."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import Date, DateTime, Dialect
from sqlalchemy.types import TypeDecorator


class LegacyDate(TypeDecorator[date]):
    """DATE column that may contain MySQL "zero dates" ('0000-00-00'): read as None."""

    impl = Date
    cache_ok = True

    def process_result_value(self, value: Any, dialect: Dialect) -> date | None:
        return value if isinstance(value, date) else None


class LegacyDateTime(TypeDecorator[datetime]):
    """DATETIME column that may contain '0000-00-00 00:00:00': read as None.

    Values are naive local times (Europe/Rome), as written by the legacy application.
    """

    impl = DateTime
    cache_ok = True

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        return value if isinstance(value, datetime) else None
