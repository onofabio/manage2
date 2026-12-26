from typing import Literal

from pydantic import BaseModel

from app.schemas.settings import MenuLabels


class UserRead(BaseModel):
    id: int
    username: str
    email: str
    is_administrator: bool
    is_superadmin: bool
    perms: int
    locale: Literal["it", "en"]
    # FR-96: names chosen by the administrators for the menu items; "" = standard name.
    menu_labels: MenuLabels
