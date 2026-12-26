from fastapi import APIRouter

from app.api.v1 import (
    auth,
    companies,
    contacts,
    health,
    notes,
    proposals,
    reminders,
    settings,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(companies.router)
api_router.include_router(contacts.router)
api_router.include_router(notes.router)
api_router.include_router(reminders.router)
api_router.include_router(proposals.router)
api_router.include_router(settings.router)
api_router.include_router(users.router)
