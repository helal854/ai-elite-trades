"""External APIs management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.plugins import ExternalAPI
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_apis(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all external APIs."""
    result = await db.execute(select(ExternalAPI))
    apis = result.scalars().all()
    return {"apis": [a.dict() for a in apis]}
