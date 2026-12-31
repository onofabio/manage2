"""iCalendar object of a reminder (FR-62): one event of 30 minutes, built in memory."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from app.services.rfc_text import clean, document, escape

DURATION = timedelta(minutes=30)
_SEQUENCE_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
_TIMEZONE = [
    "BEGIN:VTIMEZONE",
    "TZID:Europe/Rome",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:+0100",
    "TZOFFSETTO:+0200",
    "TZNAME:CEST",
    "DTSTART:19700329T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:+0200",
    "TZOFFSETTO:+0100",
    "TZNAME:CET",
    "DTSTART:19701025T030000",
    "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
]

type Method = Literal["PUBLISH", "REQUEST", "CANCEL"]


@dataclass(frozen=True)
class Event:
    """Values of a reminder, detached from the database session."""

    reminder_id: int
    title: str
    description: str
    due: datetime  # naive Europe/Rome
    alert: int  # minutes before `due`; negative = none


def _local(moment: datetime) -> str:
    return moment.strftime("%Y%m%dT%H%M%S")


def calendar(
    event: Event,
    method: Method,
    *,
    organizer: str = "",
    attendee: str = "",
    now: datetime | None = None,
) -> bytes:
    """`organizer` and `attendee` are addresses already validated by the caller.

    UID is stable; SEQUENCE grows with time, so a later message replaces the earlier event.
    """
    stamp = now or datetime.now(UTC)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//313 Group//Manage 2.0//IT",
        f"METHOD:{method}",
        *_TIMEZONE,
        "BEGIN:VEVENT",
        f"UID:reminder-{event.reminder_id}@manage2",
        f"DTSTAMP:{stamp.strftime('%Y%m%dT%H%M%SZ')}",
        f"SEQUENCE:{max(0, int((stamp - _SEQUENCE_EPOCH).total_seconds()))}",
        f"DTSTART;TZID=Europe/Rome:{_local(event.due)}",
        f"DTEND;TZID=Europe/Rome:{_local(event.due + DURATION)}",
        "SUMMARY:" + escape(clean(event.title)),
        "DESCRIPTION:" + escape(clean(event.description)),
        "STATUS:" + ("CANCELLED" if method == "CANCEL" else "CONFIRMED"),
    ]
    if organizer:
        lines.append(f"ORGANIZER:mailto:{organizer}")
    if attendee:
        lines.append(f"ATTENDEE;ROLE=REQ-PARTICIPANT;RSVP=FALSE:mailto:{attendee}")
    if method != "CANCEL" and event.alert >= 0:
        lines += [
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "DESCRIPTION:" + escape(clean(event.title)),
            f"TRIGGER:-PT{event.alert}M",
            "END:VALARM",
        ]
    lines += ["END:VEVENT", "END:VCALENDAR"]
    return document(lines)
