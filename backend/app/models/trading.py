"""
Trading-related models: traders, signals, positions, market data, AI decisions.
"""
from sqlalchemy import (
    Column, String, Text, Float, Integer, DateTime, JSON, Index, 
    Enum, Boolean, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.base import BaseModel, TimestampMixin


class TraderStatus(str, enum.Enum):
    """Trader status enumeration."""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class Trader(BaseModel, TimestampMixin):
    """Elite traders from RapidAPI leaderboard."""
    
    __tablename__ = "traders"
    
    source_uid = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    win_rate = Column(Float, nullable=True, index=True)
    roi_30d = Column(Float, nullable=True)
    pnl_30d_usd = Column(Float, nullable=True)
    days_active = Column(Integer, nullable=True)
    profile_url = Column(String(500), nullable=True)
    status = Column(Enum(TraderStatus), default=TraderStatus.ACTIVE, nullable=False, index=True)
    last_synced_at = Column(DateTime, nullable=True)
    meta_json = Column(JSON, nullable=True)
    
    # Relationships
    signals = relationship("Signal", back_populates="trader")
    telegram_topic = relationship("TelegramTopic", back_populates="trader", uselist=False)
    position_snapshots = relationship("PositionSnapshot", back_populates="trader")
    
    __table_args__ = (
        Index("ix_traders_source_uid", "source_uid"),
        Index("ix_traders_status", "status"),
        Index("ix_traders_win_rate", "win_rate"),
    )


class TelegramTopic(BaseModel, TimestampMixin):
    """Telegram Forum Topic mapping per trader."""
    
    __tablename__ = "telegram_topics"
    
    trader_id = Column(Integer, ForeignKey("traders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    chat_id = Column(String(100), nullable=False)
    thread_id = Column(Integer, nullable=False)
    topic_title = Column(String(255), nullable=False)
    
    # Relationship
    trader = relationship("Trader", back_populates="telegram_topic")
    
    __table_args__ = (
        Index("ix_telegram_topics_trader_id", "trader_id"),
    )


class PositionSnapshot(BaseModel, TimestampMixin):
    """Raw and normalized position snapshots from data sources."""
    
    __tablename__ = "position_snapshots"
    
    trader_id = Column(Integer, ForeignKey("traders.id", ondelete="CASCADE"), nullable=False, index=True)
    ts = Column(DateTime, nullable=False, index=True)
    raw_payload_jsonb = Column(JSON, nullable=False)
    normalized_jsonb = Column(JSON, nullable=False)
    hash = Column(String(64), nullable=True, index=True)  # For deduplication
    
    # Relationship
    trader = relationship("Trader", back_populates="position_snapshots")
    
    __table_args__ = (
        Index("ix_position_snapshots_trader_id", "trader_id"),
        Index("ix_position_snapshots_ts", "ts"),
        Index("ix_position_snapshots_hash", "hash"),
    )


class SignalStatus(str, enum.Enum):
    """Signal status enumeration."""
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"


class SignalSide(str, enum.Enum):
    """Signal side enumeration."""
    LONG = "LONG"
    SHORT = "SHORT"


class Signal(BaseModel, TimestampMixin):
    """Trading signals with TP/SL targets."""
    
    __tablename__ = "signals"
    
    trader_id = Column(Integer, ForeignKey("traders.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), nullable=False, index=True)
    side = Column(Enum(SignalSide), nullable=False, index=True)
    leverage = Column(Integer, nullable=True)
    margin_mode = Column(String(20), nullable=True)
    entry = Column(Float, nullable=False)
    entry_zone_jsonb = Column(JSON, nullable=True)
    tp_jsonb = Column(JSON, nullable=True)  # {tp1, tp2, tp3, partials}
    sl = Column(Float, nullable=True)
    rr = Column(String(20), nullable=True)  # Risk:Reward ratio
    status = Column(Enum(SignalStatus), default=SignalStatus.ACTIVE, nullable=False, index=True)
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    closed_at = Column(DateTime, nullable=True)
    flags_jsonb = Column(JSON, nullable=True)  # {tp1_hit, tp2_hit, tp3_hit, sl_hit, move_be, trailing}
    
    # Relationship
    trader = relationship("Trader", back_populates="signals")
    events = relationship("SignalEvent", back_populates="signal", cascade="all, delete-orphan")
    ai_decisions = relationship("AIDecision", back_populates="signal")
    telegram_messages = relationship("TelegramMessage", back_populates="signal")
    
    __table_args__ = (
        Index("ix_signals_trader_id", "trader_id"),
        Index("ix_signals_symbol", "symbol"),
        Index("ix_signals_status", "status"),
        Index("ix_signals_opened_at", "opened_at"),
        # Enforce unique active signal per trader+symbol+side
        UniqueConstraint("trader_id", "symbol", "side", name="uq_active_signal_per_trader_symbol_side"),
    )


class SignalEventType(str, enum.Enum):
    """Signal event type enumeration."""
    OPEN = "OPEN"
    SCALE_IN = "SCALE_IN"
    CLOSE = "CLOSE"
    TP1_HIT = "TP1_HIT"
    TP2_HIT = "TP2_HIT"
    TP3_HIT = "TP3_HIT"
    SL_HIT = "SL_HIT"
    MOVE_BE = "MOVE_BE"
    TRAIL_UPDATE = "TRAIL_UPDATE"


class SignalEvent(BaseModel):
    """Signal event history timeline."""
    
    __tablename__ = "signal_events"
    
    signal_id = Column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(Enum(SignalEventType), nullable=False, index=True)
    payload_jsonb = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationship
    signal = relationship("Signal", back_populates="events")
    
    __table_args__ = (
        Index("ix_signal_events_signal_id", "signal_id"),
        Index("ix_signal_events_event_type", "event_type"),
        Index("ix_signal_events_created_at", "created_at"),
    )


class MarketSnapshot(BaseModel, TimestampMixin):
    """Market data snapshots from Binance/OKX."""
    
    __tablename__ = "market_snapshots"
    
    source = Column(String(50), nullable=False, index=True)  # BINANCE, OKX
    symbol = Column(String(50), nullable=False, index=True)
    timeframe = Column(String(10), nullable=True)  # 15m, 1h
    ts = Column(DateTime, nullable=False, index=True)
    data_jsonb = Column(JSON, nullable=False)
    
    __table_args__ = (
        Index("ix_market_snapshots_source", "source"),
        Index("ix_market_snapshots_symbol", "symbol"),
        Index("ix_market_snapshots_ts", "ts"),
    )


class AIDecision(BaseModel, TimestampMixin):
    """GPT-4o decision engine results."""
    
    __tablename__ = "ai_decisions"
    
    signal_id = Column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=True, index=True)
    trader_id = Column(Integer, ForeignKey("traders.id", ondelete="CASCADE"), nullable=True, index=True)
    approve = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False, index=True)
    risk_score = Column(Integer, nullable=True)
    direction_alignment = Column(String(50), nullable=True)
    reason_codes = Column(JSON, nullable=True)
    summary_ar = Column(Text, nullable=True)
    input_jsonb = Column(JSON, nullable=False)
    output_jsonb = Column(JSON, nullable=False)
    latency_ms = Column(Integer, nullable=True)
    model = Column(String(50), nullable=True)
    
    # Relationship
    signal = relationship("Signal", back_populates="ai_decisions")
    
    __table_args__ = (
        Index("ix_ai_decisions_signal_id", "signal_id"),
        Index("ix_ai_decisions_trader_id", "trader_id"),
        Index("ix_ai_decisions_confidence", "confidence"),
        Index("ix_ai_decisions_approve", "approve"),
    )
