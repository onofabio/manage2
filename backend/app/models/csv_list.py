"""Helpers for the legacy multi-value columns stored as comma-separated text.

Examples: customer.assignedUser, reminders.users (comma-separated usernames).
Kept as text to stay compatible with the legacy schema (SPEC v0.6).
"""


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def join_csv(items: list[str]) -> str:
    return ",".join(dict.fromkeys(item.strip() for item in items if item.strip()))
