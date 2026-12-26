from datetime import datetime
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Europe/Rome")


def now_local() -> datetime:
    """Naive local time, the format the legacy tables use (FR-DATA-04)."""
    return datetime.now(LOCAL_TZ).replace(tzinfo=None, microsecond=0)
