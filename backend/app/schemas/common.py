from pydantic import BaseModel


class Page[T](BaseModel):
    """Paginated list response (backend/CLAUDE.md: `{items, total}`)."""

    items: list[T]
    total: int
    page: int
    page_size: int
