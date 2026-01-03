# Stage 1 Data Models Guide - Outbox Pattern & Signal Detection Engine

## Overview

This document provides a comprehensive guide to the **existing, production-ready data models** that support the Outbox Pattern and Signal Detection Engine for Stage 1 implementation. All models are already defined in the codebase and ready to use.

**Key Files:**
- `backend/app/models/messaging.py` - Outbox Pattern models
- `backend/app/models/trading.py` - Signal Detection models
- `backend/app/models/base.py` - Base model classes

---

## 🔄 Outbox Pattern Models

### 1. OutboxEvent Model

**Purpose:** Implements the Outbox Pattern for reliable, idempotent message delivery with retry logic and dead-letter handling.

**Location:** `backend/app/models/messaging.py`

**Schema:**

```python
class OutboxEvent(BaseModel, TimestampMixin):
    """Outbox pattern for reliable message delivery with idempotency."""
    
    __tablename__ = "outbox_events"
    
    # Core fields
    id = Column(Integer, primary_key=True)  # From BaseModel
    event_key = Column(String(500), unique=True, nullable=False, index=True)
    event_type = Column(Enum(OutboxEventType), nullable=False, index=True)
    
    # Foreign keys (nullable for flexibility)
    trader_id = Column(Integer, nullable=True, index=True)
    signal_id = Column(Integer, nullable=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    
    # Payload and status
    payload_jsonb = Column(JSON, nullable=False)
    status = Column(Enum(OutboxStatus), default=OutboxStatus.PENDING, nullable=False, index=True)
    
    # Retry mechanism
    retry_count = Column(Integer, default=0, nullable=False)
    next_retry_at = Column(DateTime, nullable=True, index=True)
    
    # Locking mechanism (for atomic claiming)
    locked_at = Column(DateTime, nullable=True)
    locked_by = Column(String(255), nullable=True)  # Worker instance ID
    
    # Error tracking
    last_error = Column(Text, nullable=True)
    
    # Timestamps (from TimestampMixin)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `event_key` | String(500) | Idempotency key (unique) | `signal_open_123_BTCUSDT_LONG` |
| `event_type` | Enum | Type of event | `SIGNAL_OPEN`, `TP1_HIT`, `SL_HIT` |
| `trader_id` | Integer | Related trader (optional) | `42` |
| `signal_id` | Integer | Related signal (optional) | `123` |
| `user_id` | Integer | Related user (optional) | `789` |
| `payload_jsonb` | JSON | Event data | `{"symbol": "BTCUSDT", "side": "LONG", ...}` |
| `status` | Enum | Current status | `PENDING`, `PROCESSING`, `SENT`, `FAILED`, `DEAD` |
| `retry_count` | Integer | Number of retries | `0`, `1`, `2`, ... |
| `next_retry_at` | DateTime | When to retry next | `2026-01-03 10:30:00` |
| `locked_at` | DateTime | When locked by worker | `2026-01-03 10:25:00` |
| `locked_by` | String(255) | Worker instance ID | `worker_telegram_1_abc123` |
| `last_error` | Text | Last error message | `Telegram API timeout` |

**Indexes:**
- `event_key` (unique) - Fast idempotency checks
- `status` - Fast filtering by status
- `next_retry_at` - Fast retry queue queries
- `event_type` - Fast filtering by type

---

### 2. OutboxStatus Enum

**Purpose:** Defines the lifecycle states of an outbox event.

```python
class OutboxStatus(str, enum.Enum):
    PENDING = "PENDING"        # Waiting to be processed
    PROCESSING = "PROCESSING"  # Currently being processed by a worker
    SENT = "SENT"              # Successfully delivered
    FAILED = "FAILED"          # Failed but will retry
    DEAD = "DEAD"              # Failed max retries, moved to dead-letter
```

**State Transitions:**

```
PENDING → PROCESSING → SENT (success)
                    ↓
                  FAILED → PROCESSING (retry) → SENT
                    ↓
                  DEAD (after max retries)
```

---

### 3. OutboxEventType Enum

**Purpose:** Defines all possible event types that can be sent through the Outbox.

```python
class OutboxEventType(str, enum.Enum):
    # Signal events
    SIGNAL_OPEN = "SIGNAL_OPEN"
    TELEGRAM_SCALE_IN = "TELEGRAM_SCALE_IN"
    TELEGRAM_CLOSE = "TELEGRAM_CLOSE"
    
    # Take Profit events
    TP1_HIT = "TP1_HIT"
    TP2_HIT = "TP2_HIT"
    TP3_HIT = "TP3_HIT"
    
    # Stop Loss events
    SL_HIT = "SL_HIT"
    
    # Position management events
    MOVE_BE = "MOVE_BE"              # Move stop to break-even
    TRAIL_UPDATE = "TRAIL_UPDATE"    # Trailing stop update
    
    # Billing events
    INVOICE_CREATED = "INVOICE_CREATED"
    SUB_CONFIRMED = "SUB_CONFIRMED"
    ACCESS_GRANTED = "ACCESS_GRANTED"
    ACCESS_REVOKED = "ACCESS_REVOKED"
```

---

### 4. TelegramMessage Model

**Purpose:** Tracks sent Telegram messages for threading (reply-to) functionality.

```python
class TelegramMessage(BaseModel, TimestampMixin):
    """Telegram message tracking for threading and replies."""
    
    __tablename__ = "telegram_messages"
    
    outbox_id = Column(Integer, ForeignKey("outbox_events.id", ondelete="SET NULL"), nullable=True, index=True)
    signal_id = Column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=True, index=True)
    event_type = Column(String(50), nullable=False)
    chat_id = Column(String(100), nullable=False, index=True)
    thread_id = Column(Integer, nullable=True)  # Forum Topic ID
    message_id = Column(Integer, nullable=False)  # Telegram message_id for reply-to
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationship
    signal = relationship("Signal", back_populates="telegram_messages")
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `outbox_id` | Integer | Link to outbox event | `456` |
| `signal_id` | Integer | Link to signal | `123` |
| `event_type` | String | Event type | `SIGNAL_OPEN`, `TP1_HIT` |
| `chat_id` | String | Telegram chat ID | `-1001234567890` |
| `thread_id` | Integer | Forum Topic thread ID | `42` |
| `message_id` | Integer | Telegram message ID | `12345` |
| `sent_at` | DateTime | When sent | `2026-01-03 10:30:00` |

**Usage:** When sending follow-up messages (TP hit, SL hit), query this table to get the original `message_id` and use it as `reply_to_message_id` in Telegram API.

---

## 📊 Signal Detection Models

### 5. Trader Model

**Purpose:** Stores elite traders from RapidAPI leaderboard.

```python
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
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `source_uid` | String(255) | RapidAPI trader UID (unique) | `5F9C7E8A1B2D3E4F` |
| `name` | String(255) | Trader nickname | `CryptoKing` |
| `win_rate` | Float | Win rate percentage | `68.5` |
| `roi_30d` | Float | 30-day ROI percentage | `125.3` |
| `pnl_30d_usd` | Float | 30-day PnL in USD | `45000.00` |
| `days_active` | Integer | Days active on leaderboard | `180` |
| `profile_url` | String(500) | Binance profile URL | `https://www.binance.com/...` |
| `status` | Enum | Trader status | `ACTIVE`, `INACTIVE`, `SUSPENDED` |
| `last_synced_at` | DateTime | Last sync timestamp | `2026-01-03 10:30:00` |
| `meta_json` | JSON | Additional metadata | `{"rank": 5, "followers": 1200}` |

---

### 6. TelegramTopic Model

**Purpose:** Maps traders to their dedicated Telegram Forum Topics.

```python
class TelegramTopic(BaseModel, TimestampMixin):
    """Telegram Forum Topic mapping per trader."""
    
    __tablename__ = "telegram_topics"
    
    trader_id = Column(Integer, ForeignKey("traders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    chat_id = Column(String(100), nullable=False)
    thread_id = Column(Integer, nullable=False)
    topic_title = Column(String(255), nullable=False)
    
    # Relationship
    trader = relationship("Trader", back_populates="telegram_topic")
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `trader_id` | Integer | Related trader (unique) | `42` |
| `chat_id` | String(100) | Telegram supergroup chat ID | `-1001234567890` |
| `thread_id` | Integer | Forum Topic thread ID | `15` |
| `topic_title` | String(255) | Topic title | `🏆 CryptoKing (Rank #5)` |

**Usage:** When sending signals for a trader, query this table to get the `thread_id` and send messages to that specific topic.

---

### 7. PositionSnapshot Model

**Purpose:** Stores raw and normalized position data from RapidAPI for signal detection.

```python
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
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `trader_id` | Integer | Related trader | `42` |
| `ts` | DateTime | Snapshot timestamp | `2026-01-03 10:30:00` |
| `raw_payload_jsonb` | JSON | Raw RapidAPI response | `{"otherPositionRetList": [...]}` |
| `normalized_jsonb` | JSON | Normalized position data | `[{"symbol": "BTCUSDT", "side": "LONG", ...}]` |
| `hash` | String(64) | SHA256 hash for deduplication | `a3f2b1c9...` |

**Normalized JSON Structure:**

```json
[
  {
    "symbol": "BTCUSDT",
    "side": "LONG",
    "quantity": 1.5,
    "entry_price": 42000.0,
    "mark_price": 42500.0,
    "leverage": 10,
    "margin_mode": "ISOLATED",
    "pnl": 750.0,
    "pnl_percent": 1.19,
    "notional_usd": 63750.0
  }
]
```

---

### 8. Signal Model

**Purpose:** Stores trading signals with TP/SL targets and status tracking.

```python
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
    tp_jsonb = Column(JSON, nullable=True)
    sl = Column(Float, nullable=True)
    rr = Column(String(20), nullable=True)
    status = Column(Enum(SignalStatus), default=SignalStatus.ACTIVE, nullable=False, index=True)
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    closed_at = Column(DateTime, nullable=True)
    flags_jsonb = Column(JSON, nullable=True)
    
    # Relationships
    trader = relationship("Trader", back_populates="signals")
    events = relationship("SignalEvent", back_populates="signal", cascade="all, delete-orphan")
    ai_decisions = relationship("AIDecision", back_populates="signal")
    telegram_messages = relationship("TelegramMessage", back_populates="signal")
    
    __table_args__ = (
        UniqueConstraint("trader_id", "symbol", "side", name="uq_active_signal_per_trader_symbol_side"),
    )
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `trader_id` | Integer | Related trader | `42` |
| `symbol` | String(50) | Trading pair | `BTCUSDT` |
| `side` | Enum | Position side | `LONG`, `SHORT` |
| `leverage` | Integer | Leverage | `10` |
| `margin_mode` | String(20) | Margin mode | `ISOLATED`, `CROSS` |
| `entry` | Float | Entry price | `42000.0` |
| `entry_zone_jsonb` | JSON | Entry zone range | `{"min": 41800, "max": 42200}` |
| `tp_jsonb` | JSON | Take profit targets | `{"tp1": 43000, "tp2": 44000, "tp3": 45000, "partials": [0.3, 0.3, 0.4]}` |
| `sl` | Float | Stop loss | `40500.0` |
| `rr` | String(20) | Risk:Reward ratio | `1:3` |
| `status` | Enum | Signal status | `ACTIVE`, `CLOSED`, `REJECTED` |
| `opened_at` | DateTime | When opened | `2026-01-03 10:30:00` |
| `closed_at` | DateTime | When closed | `2026-01-03 15:45:00` |
| `flags_jsonb` | JSON | Status flags | `{"tp1_hit": true, "tp2_hit": false, "move_be": true}` |

**Unique Constraint:** Prevents duplicate active signals for the same trader+symbol+side combination.

---

### 9. SignalEvent Model

**Purpose:** Records the timeline of events for each signal (OPEN, SCALE_IN, TP hits, etc.).

```python
class SignalEvent(BaseModel):
    """Signal event history timeline."""
    
    __tablename__ = "signal_events"
    
    signal_id = Column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(Enum(SignalEventType), nullable=False, index=True)
    payload_jsonb = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationship
    signal = relationship("Signal", back_populates="events")
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `signal_id` | Integer | Related signal | `123` |
| `event_type` | Enum | Event type | `OPEN`, `SCALE_IN`, `TP1_HIT`, `CLOSE` |
| `payload_jsonb` | JSON | Event data | `{"price": 43000, "quantity": 0.5}` |
| `created_at` | DateTime | Event timestamp | `2026-01-03 10:30:00` |

**Event Types:**

```python
class SignalEventType(str, enum.Enum):
    OPEN = "OPEN"                # Signal opened
    SCALE_IN = "SCALE_IN"        # Position scaled in
    CLOSE = "CLOSE"              # Signal closed
    TP1_HIT = "TP1_HIT"          # Take profit 1 hit
    TP2_HIT = "TP2_HIT"          # Take profit 2 hit
    TP3_HIT = "TP3_HIT"          # Take profit 3 hit
    SL_HIT = "SL_HIT"            # Stop loss hit
    MOVE_BE = "MOVE_BE"          # Moved to break-even
    TRAIL_UPDATE = "TRAIL_UPDATE" # Trailing stop updated
```

---

### 10. AIDecision Model

**Purpose:** Stores GPT-4o gate decisions for signals (Stage 2, but schema ready).

```python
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
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `signal_id` | Integer | Related signal | `123` |
| `trader_id` | Integer | Related trader | `42` |
| `approve` | Boolean | Approval decision | `true`, `false` |
| `confidence` | Float | Confidence score (0-1) | `0.87` |
| `risk_score` | Integer | Risk score (1-10) | `3` |
| `direction_alignment` | String | Market alignment | `WITH_TREND`, `AGAINST_TREND` |
| `reason_codes` | JSON | Rejection reasons | `["RSI_OVERBOUGHT", "LOW_VOLUME"]` |
| `summary_ar` | Text | Arabic summary | `إشارة قوية مع اتجاه السوق` |
| `input_jsonb` | JSON | GPT input | `{"signal": {...}, "market": {...}}` |
| `output_jsonb` | JSON | GPT output | `{"approve": true, "confidence": 0.87, ...}` |
| `latency_ms` | Integer | API latency | `2340` |
| `model` | String | Model used | `gpt-4o` |

---

## 🔗 Relationships Diagram

```
Trader (1) ─────────── (N) PositionSnapshot
  │
  ├─── (1:1) TelegramTopic
  │
  ├─── (1:N) Signal
  │              │
  │              ├─── (1:N) SignalEvent
  │              │
  │              ├─── (1:N) AIDecision
  │              │
  │              └─── (1:N) TelegramMessage
  │
  └─── (1:N) AIDecision

OutboxEvent (1) ─────── (1) TelegramMessage (optional)
```

---

## 💡 Usage Examples

### Example 1: Creating an Outbox Event for SIGNAL_OPEN

```python
from app.models.messaging import OutboxEvent, OutboxEventType, OutboxStatus
from datetime import datetime

# Create event_key for idempotency
event_key = f"signal_open_{signal.id}_{signal.symbol}_{signal.side}"

# Create outbox event
outbox_event = OutboxEvent(
    event_key=event_key,
    event_type=OutboxEventType.SIGNAL_OPEN,
    trader_id=signal.trader_id,
    signal_id=signal.id,
    payload_jsonb={
        "symbol": signal.symbol,
        "side": signal.side,
        "entry": signal.entry,
        "tp": signal.tp_jsonb,
        "sl": signal.sl,
        "leverage": signal.leverage,
    },
    status=OutboxStatus.PENDING,
    retry_count=0,
    next_retry_at=None,
)

db.add(outbox_event)
db.commit()
```

### Example 2: Detecting OPEN Signal

```python
from app.models.trading import Signal, SignalEvent, SignalEventType, SignalSide, SignalStatus

# Compare current and previous position snapshots
current_positions = current_snapshot.normalized_jsonb
previous_positions = previous_snapshot.normalized_jsonb if previous_snapshot else []

# Find new positions (OPEN signal)
for position in current_positions:
    symbol = position["symbol"]
    side = position["side"]
    
    # Check if position exists in previous snapshot
    previous_position = next((p for p in previous_positions if p["symbol"] == symbol and p["side"] == side), None)
    
    if not previous_position:
        # New position detected - create OPEN signal
        signal = Signal(
            trader_id=trader.id,
            symbol=symbol,
            side=SignalSide[side],
            leverage=position["leverage"],
            margin_mode=position["margin_mode"],
            entry=position["entry_price"],
            status=SignalStatus.ACTIVE,
            opened_at=datetime.utcnow(),
        )
        db.add(signal)
        db.flush()  # Get signal.id
        
        # Create OPEN event
        event = SignalEvent(
            signal_id=signal.id,
            event_type=SignalEventType.OPEN,
            payload_jsonb=position,
            created_at=datetime.utcnow(),
        )
        db.add(event)
        db.commit()
```

### Example 3: Atomic Outbox Claim (Worker)

```python
from app.models.messaging import OutboxEvent, OutboxStatus
from datetime import datetime, timedelta
import uuid

# Generate worker instance ID
worker_id = f"worker_telegram_{uuid.uuid4().hex[:8]}"

# Claim events atomically with SELECT FOR UPDATE
query = (
    db.query(OutboxEvent)
    .filter(
        OutboxEvent.status == OutboxStatus.PENDING,
        OutboxEvent.next_retry_at <= datetime.utcnow(),
        OutboxEvent.locked_at == None,  # Not locked
    )
    .order_by(OutboxEvent.created_at)
    .limit(10)
    .with_for_update(skip_locked=True)  # Skip locked rows
)

events = query.all()

# Lock claimed events
for event in events:
    event.status = OutboxStatus.PROCESSING
    event.locked_at = datetime.utcnow()
    event.locked_by = worker_id

db.commit()

# Process events...
```

### Example 4: Tracking Telegram Message for Threading

```python
from app.models.messaging import TelegramMessage

# After sending message to Telegram
telegram_response = bot.send_message(
    chat_id=chat_id,
    message_thread_id=thread_id,
    text=message_text,
)

# Store message for threading
telegram_message = TelegramMessage(
    outbox_id=outbox_event.id,
    signal_id=signal.id,
    event_type="SIGNAL_OPEN",
    chat_id=chat_id,
    thread_id=thread_id,
    message_id=telegram_response.message_id,
    sent_at=datetime.utcnow(),
)

db.add(telegram_message)
db.commit()

# Later, when sending TP1_HIT update, retrieve original message_id
original_message = (
    db.query(TelegramMessage)
    .filter(
        TelegramMessage.signal_id == signal.id,
        TelegramMessage.event_type == "SIGNAL_OPEN",
    )
    .first()
)

# Send as reply
bot.send_message(
    chat_id=chat_id,
    message_thread_id=thread_id,
    text=tp1_message_text,
    reply_to_message_id=original_message.message_id,  # Thread it!
)
```

---

## 🎯 Key Design Decisions

### 1. Idempotency via `event_key`

The `event_key` field ensures that duplicate events are never processed. Format:

```
{event_type}_{signal_id}_{additional_context}

Examples:
- signal_open_123_BTCUSDT_LONG
- tp1_hit_123
- scale_in_123_1 (for first scale-in)
- scale_in_123_2 (for second scale-in)
```

**Implementation:**
```python
# Before creating outbox event, check if event_key exists
existing = db.query(OutboxEvent).filter(OutboxEvent.event_key == event_key).first()
if existing:
    return  # Skip duplicate
```

### 2. Atomic Claiming with Database Leases

The `locked_at` and `locked_by` fields implement database-level locking to prevent multiple workers from processing the same event.

**Key Features:**
- `SELECT FOR UPDATE SKIP LOCKED` - Skip locked rows
- Lease timeout: 5 minutes (stale locks released)
- Worker instance ID: Unique per worker process

### 3. Exponential Backoff Retry

The `retry_count` and `next_retry_at` fields implement retry logic:

```python
# Calculate next retry time
base_delay = 10  # seconds
next_retry_delay = (2 ** event.retry_count) * base_delay
event.next_retry_at = datetime.utcnow() + timedelta(seconds=next_retry_delay)
event.retry_count += 1

# Retry schedule:
# Retry 1: 10s
# Retry 2: 20s
# Retry 3: 40s
# Retry 4: 80s
# Retry 5: 160s
# After 5 retries → DEAD
```

### 4. Unique Constraint on Active Signals

The `UniqueConstraint("trader_id", "symbol", "side")` prevents duplicate active signals for the same trader+symbol+side combination.

**Why:** A trader can only have one active LONG position on BTCUSDT at a time. If they close and reopen, the old signal is closed first.

### 5. JSON Fields for Flexibility

`payload_jsonb`, `tp_jsonb`, `flags_jsonb`, `normalized_jsonb` use JSON for flexible, schema-less data storage.

**Benefits:**
- Easy to add new fields without migrations
- Store complex nested data
- Query with JSON operators (PostgreSQL)

**Example Query:**
```python
# Find signals with TP1 hit
signals = db.query(Signal).filter(
    Signal.flags_jsonb["tp1_hit"].astext.cast(Boolean) == True
).all()
```

---

## 🧪 Testing Checklist

### Outbox Pattern Tests
- [ ] Event creation with unique `event_key`
- [ ] Duplicate event prevention (same `event_key`)
- [ ] Atomic claiming with multiple workers
- [ ] Retry logic with exponential backoff
- [ ] DEAD state transition after max retries
- [ ] Stale lock release (5-minute timeout)

### Signal Detection Tests
- [ ] OPEN signal detection (new position)
- [ ] SCALE_IN detection (quantity increase)
- [ ] CLOSE detection (position disappears)
- [ ] Unique constraint enforcement (no duplicate active signals)
- [ ] Signal event timeline creation
- [ ] Position snapshot deduplication (hash)

---

## 📚 Related Documentation

- **Implementation Plan:** `IMPLEMENTATION_PLAN.md` - Stage 1 tasks
- **Project Summary:** `PROJECT_SUMMARY.md` - Architecture overview
- **Runbook:** `RUNBOOK.md` - Operational procedures

---

## ✅ Summary

All data models for Stage 1 are **production-ready and fully implemented**. The schema includes:

**Outbox Pattern:**
- ✅ `OutboxEvent` - Idempotent, retryable, atomic claiming
- ✅ `TelegramMessage` - Message tracking for threading
- ✅ Enums: `OutboxStatus`, `OutboxEventType`

**Signal Detection:**
- ✅ `Trader` - Elite traders from RapidAPI
- ✅ `TelegramTopic` - Forum topic mapping
- ✅ `PositionSnapshot` - Raw + normalized position data
- ✅ `Signal` - Trading signals with TP/SL
- ✅ `SignalEvent` - Event timeline
- ✅ `AIDecision` - GPT-4o decisions (Stage 2)

**Next Steps:**
1. Review this guide
2. Implement worker business logic using these models
3. Write tests for each model
4. Deploy and verify

**Questions?** Refer to the code in `backend/app/models/` for full implementation details.

---

**Document Version:** 1.0  
**Last Updated:** January 3, 2026  
**Author:** Manus AI
