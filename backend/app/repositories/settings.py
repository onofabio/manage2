from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.lookup import Setting

ONLY_ADMIN_CAN_DELETE = "ONLY_ADMIN_CAN_DELETE"


def category(db: Session, name: str) -> dict[str, str]:
    """Values of one category of the legacy `settings` table, by name."""
    rows = db.scalars(select(Setting).where(Setting.category == name)).all()
    return {row.name: row.value for row in rows}


def save(db: Session, category_name: str, values: dict[str, str]) -> None:
    """Write the values, one row per name as in the legacy app, which reads the same table."""
    for name, value in values.items():
        setting = db.get(Setting, name)
        if setting is None:
            db.add(Setting(name=name, value=value, category=category_name))
        else:
            setting.value = value
            setting.category = category_name


def delete(db: Session, name: str) -> None:
    setting = db.get(Setting, name)
    if setting is not None:
        db.delete(setting)


def only_admin_can_delete(db: Session) -> bool:
    """FR-AUTH-03: the saved choice, or the environment default until there is one."""
    value = db.scalar(select(Setting.value).where(Setting.name == ONLY_ADMIN_CAN_DELETE))
    return get_settings().only_admin_can_delete if value is None else value != "0"
