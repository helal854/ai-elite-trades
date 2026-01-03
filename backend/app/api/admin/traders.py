"""Traders management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.trading import Trader
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_traders(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all traders with pagination."""
    result = await db.execute(select(Trader).limit(100))
    traders = result.scalars().all()
    return {"traders": [t.dict() for t in traders]}

@router.get("/{trader_id}")
async def get_trader(trader_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """Get trader details."""
    result = await db.execute(select(Trader).where(Trader.id == trader_id))
    trader = result.scalar_one_or_none()
    return trader.dict() if trader else {"error": "Trader not found"}
