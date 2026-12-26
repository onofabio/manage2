from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=255)
    locale: Literal["it", "en"] = "it"


class PasswordChange(BaseModel):
    """FR-05: the user changes their own password."""

    current_password: str = Field(max_length=255, repr=False)
    new_password: str = Field(max_length=255, repr=False)
