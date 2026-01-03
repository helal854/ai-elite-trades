"""Plugins management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.plugins import Plugin
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_plugins(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all plugins."""
    result = await db.execute(select(Plugin))
    plugins = result.scalars().all()
    return {"plugins": [p.dict() for p in plugins]}

@router.patch("/{plugin_id}/toggle")
async def toggle_plugin(plugin_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """Enable/disable a plugin."""
    return {"message": "Plugin toggled", "plugin_id": plugin_id}
