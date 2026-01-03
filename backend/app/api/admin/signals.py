"""Signals management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.trading import Signal
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_signals(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List all signals with pagination."""
    result = await db.execute(select(Signal).limit(100))
    signals = result.scalars().all()
    return {"signals": [s.dict() for s in signals]}

@router.get("/{signal_id}")
async def get_signal(signal_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """Get signal details with timeline."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    signal = result.scalar_one_or_none()
    return signal.dict() if signal else {"error": "Signal not found"}
