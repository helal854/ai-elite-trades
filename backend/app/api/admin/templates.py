"""Message templates management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.messaging import MessageTemplate
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_templates(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all message templates."""
    result = await db.execute(select(MessageTemplate))
    templates = result.scalars().all()
    return {"templates": [t.dict() for t in templates]}
