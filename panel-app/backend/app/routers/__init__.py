"""Router-lərin mərkəzi ixracı."""

from .admin import router as admin_router
from .ai import router as ai_router
from .analytics import router as analytics_router
from .auth import router as auth_router
from .health import router as health_router
from .items import router as items_router
from .opportunities import router as opportunities_router
from .saved_searches import router as saved_searches_router
from .state import router as state_router

__all__ = [
    "admin_router",
    "ai_router",
    "analytics_router",
    "auth_router",
    "health_router",
    "items_router",
    "opportunities_router",
    "saved_searches_router",
    "state_router",
]
