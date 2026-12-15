"""Router-lərin mərkəzi ixracı."""

from .admin import router as admin_router
from .ai import router as ai_router
from .analytics import router as analytics_router
from .auth import router as auth_router
from .companies import router as companies_router
from .exports import router as exports_router
from .health import router as health_router
from .items import router as items_router
from .notes import router as notes_router
from .notifications import router as notifications_router
from .opportunities import router as opportunities_router
from .profile import router as profile_router
from .rates import router as rates_router
from .reminders import router as reminders_router
from .saved_searches import router as saved_searches_router
from .search import router as search_router
from .settings import router as settings_router
from .state import router as state_router
from .system import router as system_router

__all__ = [
    "admin_router",
    "ai_router",
    "analytics_router",
    "auth_router",
    "companies_router",
    "exports_router",
    "health_router",
    "items_router",
    "notes_router",
    "notifications_router",
    "opportunities_router",
    "profile_router",
    "rates_router",
    "reminders_router",
    "search_router",
    "system_router",
    "saved_searches_router",
    "settings_router",
    "state_router",
]
