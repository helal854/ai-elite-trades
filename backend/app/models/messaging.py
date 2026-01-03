"""
Messaging models: Outbox pattern, Telegram messages, templates.
"""
from sqlalchemy import (
    Column, String, Text, Integer, DateTime, JSON, Index, 
    Enum, Boolean, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.base import BaseModel, TimestampMixin


class OutboxStatus(str, enum.Enum):
    """Outbox event status enumeration."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SENT = "SENT"
    FAILED = "FAILED"
    DEAD = "DEAD"


class OutboxEventType(str, enum.Enum):
    """Outbox event type enumeration."""
    SIGNAL_OPEN = "SIGNAL_OPEN"
    TELEGRAM_SCALE_IN = "TELEGRAM_SCALE_IN"
    TELEGRAM_CLOSE = "TELEGRAM_CLOSE"
    TP1_HIT = "TP1_HIT"
    TP2_HIT = "TP2_HIT"
    TP3_HIT = "TP3_HIT"
    SL_HIT = "SL_HIT"
    MOVE_BE = "MOVE_BE"
    TRAIL_UPDATE = "TRAIL_UPDATE"
    INVOICE_CREATED = "INVOICE_CREATED"
    SUB_CONFIRMED = "SUB_CONFIRMED"
    ACCESS_GRANTED = "ACCESS_GRANTED"
    ACCESS_REVOKED = "ACCESS_REVOKED"


class OutboxEvent(BaseModel, TimestampMixin):
    """Outbox pattern for reliable message delivery with idempotency."""
    
    __tablename__ = "outbox_events"
    
    event_key = Column(String(500), unique=True, nullable=False, index=True)  # Idempotency key
    event_type = Column(Enum(OutboxEventType), nullable=False, index=True)
    trader_id = Column(Integer, nullable=True, index=True)
    signal_id = Column(Integer, nullable=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    payload_jsonb = Column(JSON, nullable=False)
    status = Column(Enum(OutboxStatus), default=OutboxStatus.PENDING, nullable=False, index=True)
    retry_count = Column(Integer, default=0, nullable=False)
    next_retry_at = Column(DateTime, nullable=True, index=True)
    locked_at = Column(DateTime, nullable=True)
    locked_by = Column(String(255), nullable=True)  # Worker instance ID
    last_error = Column(Text, nullable=True)
    
    __table_args__ = (
        Index("ix_outbox_events_event_key", "event_key"),
        Index("ix_outbox_events_status", "status"),
        Index("ix_outbox_events_next_retry_at", "next_retry_at"),
        Index("ix_outbox_events_event_type", "event_type"),
    )


class TelegramMessage(BaseModel, TimestampMixin):
    """Telegram message tracking for threading and replies."""
    
    __tablename__ = "telegram_messages"
    
    outbox_id = Column(Integer, ForeignKey("outbox_events.id", ondelete="SET NULL"), nullable=True, index=True)
    signal_id = Column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=True, index=True)
    event_type = Column(String(50), nullable=False)
    chat_id = Column(String(100), nullable=False, index=True)
    thread_id = Column(Integer, nullable=True)
    message_id = Column(Integer, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationship
    signal = relationship("Signal", back_populates="telegram_messages")
    
    __table_args__ = (
        Index("ix_telegram_messages_signal_id", "signal_id"),
        Index("ix_telegram_messages_chat_id", "chat_id"),
        Index("ix_telegram_messages_outbox_id", "outbox_id"),
    )


class MessageTemplate(BaseModel, TimestampMixin):
    """Versioned message templates for Telegram notifications."""
    
    __tablename__ = "message_templates"
    
    event_type = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    template_html = Column(Text, nullable=False)
    required_variables = Column(JSON, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False)
    description = Column(Text, nullable=True)
    
    __table_args__ = (
        Index("ix_message_templates_event_type", "event_type"),
        Index("ix_message_templates_is_active", "is_active"),
    )
