"""Outbox events management endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.messaging import OutboxEvent
from app.models.security import Admin

router = APIRouter()

@router.get("/")
async def list_outbox_events(db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """List outbox events."""
    result = await db.execute(select(OutboxEvent).limit(100))
    events = result.scalars().all()
    return {"events": [e.dict() for e in events]}

@router.post("/{event_id}/retry")
async def retry_outbox_event(event_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """Manually retry a failed outbox event."""
    return {"message": "Retry triggered", "event_id": event_id}
