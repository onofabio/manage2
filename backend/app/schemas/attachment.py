from datetime import datetime

from pydantic import BaseModel


class AttachmentItem(BaseModel):
    """FR-80: an attachment as shown in the company page."""

    id: int
    name: str
    size: int | None  # bytes; None when the file is not in the storage folder
    available: bool
    uploaded_by: str
    insert_datetime: datetime
