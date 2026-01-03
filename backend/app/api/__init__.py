"""
API routers package.
"""
from fastapi import APIRouter
from app.api.admin import auth, traders, signals, outbox, plugins, apis, templates, settings, monitoring
from app.api import webhooks

# Admin router with all sub-routers
admin_router = APIRouter()
admin_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
admin_router.include_router(traders.router, prefix="/traders", tags=["Traders"])
admin_router.include_router(signals.router, prefix="/signals", tags=["Signals"])
admin_router.include_router(outbox.router, prefix="/outbox", tags=["Outbox"])
admin_router.include_router(plugins.router, prefix="/plugins", tags=["Plugins"])
admin_router.include_router(apis.router, prefix="/apis", tags=["APIs"])
admin_router.include_router(templates.router, prefix="/templates", tags=["Templates"])
admin_router.include_router(settings.router, prefix="/settings", tags=["Settings"])
admin_router.include_router(monitoring.router, prefix="/monitoring", tags=["Monitoring"])

# Webhook router
webhook_router = webhooks.router

__all__ = ["admin_router", "webhook_router"]
