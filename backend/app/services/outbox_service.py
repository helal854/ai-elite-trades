"""
Outbox Pattern Service Layer

Provides atomic claiming, retry logic, and state management for outbox events.
"""
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import uuid
import logging

from app.models.messaging import OutboxEvent, OutboxStatus, OutboxEventType
from app.core.database import get_db

logger = logging.getLogger(__name__)


class OutboxService:
    """Service for managing outbox events with atomic claiming and retry logic."""
    
    def __init__(self, db: Session, worker_id: Optional[str] = None):
        """
        Initialize OutboxService.
        
        Args:
            db: Database session
            worker_id: Unique worker instance ID (auto-generated if not provided)
        """
        self.db = db
        self.worker_id = worker_id or self._generate_worker_id()
        self.max_retries = 5
        self.base_retry_delay = 10  # seconds
        self.lease_timeout = 300  # 5 minutes
    
    @staticmethod
    def _generate_worker_id() -> str:
        """Generate unique worker instance ID."""
        return f"worker_telegram_{uuid.uuid4().hex[:8]}"
    
    def create_event(
        self,
        event_key: str,
        event_type: OutboxEventType,
        payload: dict,
        trader_id: Optional[int] = None,
        signal_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> Optional[OutboxEvent]:
        """
        Create a new outbox event with idempotency check.
        
        Args:
            event_key: Unique idempotency key
            event_type: Type of event
            payload: Event payload data
            trader_id: Related trader ID (optional)
            signal_id: Related signal ID (optional)
            user_id: Related user ID (optional)
        
        Returns:
            Created OutboxEvent or None if duplicate
        """
        # Check for existing event with same key (idempotency)
        existing = self.db.query(OutboxEvent).filter(
            OutboxEvent.event_key == event_key
        ).first()
        
        if existing:
            logger.info(f"Duplicate event_key detected: {event_key}, skipping creation")
            return None
        
        # Create new event
        event = OutboxEvent(
            event_key=event_key,
            event_type=event_type,
            trader_id=trader_id,
            signal_id=signal_id,
            user_id=user_id,
            payload_jsonb=payload,
            status=OutboxStatus.PENDING,
            retry_count=0,
            next_retry_at=datetime.utcnow(),  # Process immediately
        )
        
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        
        logger.info(f"Created outbox event: {event.id} ({event_type}) with key: {event_key}")
        return event
    
    def claim_events(self, batch_size: int = 10) -> List[OutboxEvent]:
        """
        Atomically claim pending events for processing.
        
        Uses SELECT FOR UPDATE SKIP LOCKED to prevent race conditions.
        
        Args:
            batch_size: Maximum number of events to claim
        
        Returns:
            List of claimed OutboxEvent objects
        """
        now = datetime.utcnow()
        stale_lock_threshold = now - timedelta(seconds=self.lease_timeout)
        
        # Build query for claimable events
        query = (
            self.db.query(OutboxEvent)
            .filter(
                and_(
                    OutboxEvent.status.in_([OutboxStatus.PENDING, OutboxStatus.FAILED]),
                    or_(
                        OutboxEvent.next_retry_at <= now,
                        OutboxEvent.next_retry_at.is_(None),
                    ),
                    or_(
                        OutboxEvent.locked_at.is_(None),
                        OutboxEvent.locked_at < stale_lock_threshold,  # Release stale locks
                    ),
                )
            )
            .order_by(OutboxEvent.created_at)
            .limit(batch_size)
            .with_for_update(skip_locked=True)  # Skip locked rows
        )
        
        events = query.all()
        
        if not events:
            return []
        
        # Lock claimed events
        for event in events:
            event.status = OutboxStatus.PROCESSING
            event.locked_at = now
            event.locked_by = self.worker_id
        
        self.db.commit()
        
        logger.info(f"Claimed {len(events)} events by worker {self.worker_id}")
        return events
    
    def mark_sent(self, event: OutboxEvent) -> None:
        """
        Mark event as successfully sent.
        
        Args:
            event: OutboxEvent to mark as sent
        """
        event.status = OutboxStatus.SENT
        event.locked_at = None
        event.locked_by = None
        event.last_error = None
        
        self.db.commit()
        logger.info(f"Event {event.id} marked as SENT")
    
    def mark_failed(self, event: OutboxEvent, error_message: str) -> None:
        """
        Mark event as failed and schedule retry or move to DEAD.
        
        Args:
            event: OutboxEvent to mark as failed
            error_message: Error message to store
        """
        event.retry_count += 1
        event.last_error = error_message[:1000]  # Truncate long errors
        
        if event.retry_count >= self.max_retries:
            # Move to DEAD after max retries
            event.status = OutboxStatus.DEAD
            event.locked_at = None
            event.locked_by = None
            event.next_retry_at = None
            
            logger.error(
                f"Event {event.id} moved to DEAD after {event.retry_count} retries. "
                f"Last error: {error_message}"
            )
        else:
            # Schedule retry with exponential backoff
            event.status = OutboxStatus.FAILED
            event.locked_at = None
            event.locked_by = None
            
            retry_delay = (2 ** event.retry_count) * self.base_retry_delay
            event.next_retry_at = datetime.utcnow() + timedelta(seconds=retry_delay)
            
            logger.warning(
                f"Event {event.id} marked as FAILED (retry {event.retry_count}/{self.max_retries}). "
                f"Next retry at: {event.next_retry_at}. Error: {error_message}"
            )
        
        self.db.commit()
    
    def release_lock(self, event: OutboxEvent) -> None:
        """
        Release lock on event without changing status.
        
        Useful when worker crashes or needs to abort processing.
        
        Args:
            event: OutboxEvent to release
        """
        event.locked_at = None
        event.locked_by = None
        
        self.db.commit()
        logger.info(f"Released lock on event {event.id}")
    
    def get_pending_count(self) -> int:
        """Get count of pending events."""
        return self.db.query(OutboxEvent).filter(
            OutboxEvent.status == OutboxStatus.PENDING
        ).count()
    
    def get_failed_count(self) -> int:
        """Get count of failed events."""
        return self.db.query(OutboxEvent).filter(
            OutboxEvent.status == OutboxStatus.FAILED
        ).count()
    
    def get_dead_count(self) -> int:
        """Get count of dead events."""
        return self.db.query(OutboxEvent).filter(
            OutboxEvent.status == OutboxStatus.DEAD
        ).count()
    
    def get_processing_count(self) -> int:
        """Get count of events currently being processed."""
        return self.db.query(OutboxEvent).filter(
            OutboxEvent.status == OutboxStatus.PROCESSING
        ).count()
    
    def retry_dead_events(self, limit: int = 100) -> int:
        """
        Manually retry DEAD events (admin action).
        
        Args:
            limit: Maximum number of events to retry
        
        Returns:
            Number of events moved back to PENDING
        """
        dead_events = (
            self.db.query(OutboxEvent)
            .filter(OutboxEvent.status == OutboxStatus.DEAD)
            .limit(limit)
            .all()
        )
        
        count = 0
        for event in dead_events:
            event.status = OutboxStatus.PENDING
            event.retry_count = 0
            event.next_retry_at = datetime.utcnow()
            event.last_error = None
            count += 1
        
        self.db.commit()
        logger.info(f"Retried {count} DEAD events")
        return count
    
    def release_stale_locks(self) -> int:
        """
        Release stale locks (older than lease_timeout).
        
        Returns:
            Number of locks released
        """
        stale_threshold = datetime.utcnow() - timedelta(seconds=self.lease_timeout)
        
        stale_events = (
            self.db.query(OutboxEvent)
            .filter(
                and_(
                    OutboxEvent.status == OutboxStatus.PROCESSING,
                    OutboxEvent.locked_at < stale_threshold,
                )
            )
            .all()
        )
        
        count = 0
        for event in stale_events:
            event.status = OutboxStatus.PENDING
            event.locked_at = None
            event.locked_by = None
            count += 1
        
        self.db.commit()
        logger.info(f"Released {count} stale locks")
        return count
    
    def get_stats(self) -> dict:
        """
        Get outbox statistics.
        
        Returns:
            Dictionary with counts by status
        """
        return {
            "pending": self.get_pending_count(),
            "processing": self.get_processing_count(),
            "failed": self.get_failed_count(),
            "dead": self.get_dead_count(),
            "sent": self.db.query(OutboxEvent).filter(
                OutboxEvent.status == OutboxStatus.SENT
            ).count(),
        }


def generate_event_key(event_type: str, signal_id: int, extra: str = "") -> str:
    """
    Generate idempotency key for outbox event.
    
    Args:
        event_type: Type of event (e.g., "signal_open", "tp1_hit")
        signal_id: Signal ID
        extra: Extra context (e.g., symbol, side)
    
    Returns:
        Unique event key
    
    Examples:
        >>> generate_event_key("signal_open", 123, "BTCUSDT_LONG")
        'signal_open_123_BTCUSDT_LONG'
        
        >>> generate_event_key("tp1_hit", 123)
        'tp1_hit_123'
    """
    if extra:
        return f"{event_type}_{signal_id}_{extra}"
    return f"{event_type}_{signal_id}"
