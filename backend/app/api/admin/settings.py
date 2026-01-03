"""System settings endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.system import SystemSetting
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_settings(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all system settings."""
    result = await db.execute(select(SystemSetting))
    settings = result.scalars().all()
    return {"settings": [s.dict() for s in settings]}
