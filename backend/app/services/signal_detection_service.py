"""
Signal Detection Service

Detects OPEN, SCALE-IN, and CLOSE signals by comparing position snapshots.
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.trading import (
    Trader, Signal, SignalEvent, PositionSnapshot,
    SignalStatus, SignalSide, SignalEventType
)
from app.models.messaging import OutboxEventType
from app.services.outbox_service import OutboxService, generate_event_key

logger = logging.getLogger(__name__)


class SignalDetectionService:
    """Service for detecting trading signals from position snapshots."""
    
    def __init__(self, db: Session):
        """
        Initialize SignalDetectionService.
        
        Args:
            db: Database session
        """
        self.db = db
        self.outbox_service = OutboxService(db)
    
    def normalize_position(self, raw_position: dict) -> dict:
        """
        Normalize position data from RapidAPI to standard format.
        
        Args:
            raw_position: Raw position data from RapidAPI
        
        Returns:
            Normalized position dictionary
        
        Example input (RapidAPI format):
        {
            "symbol": "BTCUSDT",
            "entryPrice": "42000.50",
            "markPrice": "42500.00",
            "pnl": "750.25",
            "roe": "0.0119",
            "amount": "1.5",
            "updateTimeStamp": 1704278400000,
            "yellow": false,
            "tradeBefore": false,
            "leverage": 10
        }
        
        Example output (normalized):
        {
            "symbol": "BTCUSDT",
            "side": "LONG",
            "quantity": 1.5,
            "entry_price": 42000.50,
            "mark_price": 42500.00,
            "leverage": 10,
            "margin_mode": "ISOLATED",
            "pnl": 750.25,
            "pnl_percent": 1.19,
            "notional_usd": 63750.0,
            "timestamp": 1704278400000
        }
        """
        # Determine side from amount sign (positive = LONG, negative = SHORT)
        amount = float(raw_position.get("amount", 0))
        side = "LONG" if amount >= 0 else "SHORT"
        quantity = abs(amount)
        
        entry_price = float(raw_position.get("entryPrice", 0))
        mark_price = float(raw_position.get("markPrice", 0))
        leverage = int(raw_position.get("leverage", 1))
        pnl = float(raw_position.get("pnl", 0))
        roe = float(raw_position.get("roe", 0))
        
        # Calculate notional value
        notional_usd = quantity * mark_price
        
        return {
            "symbol": raw_position.get("symbol"),
            "side": side,
            "quantity": quantity,
            "entry_price": entry_price,
            "mark_price": mark_price,
            "leverage": leverage,
            "margin_mode": "ISOLATED",  # Default, can be enhanced later
            "pnl": pnl,
            "pnl_percent": roe * 100,  # Convert ROE to percentage
            "notional_usd": notional_usd,
            "timestamp": raw_position.get("updateTimeStamp"),
        }
    
    def create_snapshot(
        self,
        trader: Trader,
        raw_positions: List[dict],
        timestamp: Optional[datetime] = None,
    ) -> PositionSnapshot:
        """
        Create a position snapshot from raw data.
        
        Args:
            trader: Trader object
            raw_positions: List of raw position dictionaries
            timestamp: Snapshot timestamp (defaults to now)
        
        Returns:
            Created PositionSnapshot
        """
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        # Normalize all positions
        normalized_positions = [
            self.normalize_position(pos) for pos in raw_positions
        ]
        
        # Calculate hash for deduplication
        snapshot_hash = self._calculate_snapshot_hash(normalized_positions)
        
        # Check for duplicate
        existing = (
            self.db.query(PositionSnapshot)
            .filter(
                and_(
                    PositionSnapshot.trader_id == trader.id,
                    PositionSnapshot.hash == snapshot_hash,
                )
            )
            .first()
        )
        
        if existing:
            logger.info(f"Duplicate snapshot detected for trader {trader.id}, skipping")
            return existing
        
        # Create snapshot
        snapshot = PositionSnapshot(
            trader_id=trader.id,
            ts=timestamp,
            raw_payload_jsonb={"positions": raw_positions},
            normalized_jsonb=normalized_positions,
            hash=snapshot_hash,
        )
        
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        
        logger.info(f"Created snapshot {snapshot.id} for trader {trader.id} with {len(normalized_positions)} positions")
        return snapshot
    
    def _calculate_snapshot_hash(self, normalized_positions: List[dict]) -> str:
        """
        Calculate SHA256 hash of normalized positions for deduplication.
        
        Args:
            normalized_positions: List of normalized position dictionaries
        
        Returns:
            SHA256 hash string
        """
        # Sort positions by symbol for consistent hashing
        sorted_positions = sorted(normalized_positions, key=lambda p: p["symbol"])
        
        # Create deterministic JSON string
        json_str = json.dumps(sorted_positions, sort_keys=True)
        
        # Calculate hash
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    def detect_signals(self, trader: Trader, current_snapshot: PositionSnapshot) -> List[str]:
        """
        Detect signals by comparing current snapshot with previous snapshot.
        
        Args:
            trader: Trader object
            current_snapshot: Current position snapshot
        
        Returns:
            List of detected signal types (OPEN, SCALE_IN, CLOSE)
        """
        # Get previous snapshot
        previous_snapshot = self._get_previous_snapshot(trader, current_snapshot)
        
        if not previous_snapshot:
            logger.info(f"No previous snapshot for trader {trader.id}, detecting OPEN signals only")
            return self._detect_open_signals(trader, current_snapshot)
        
        # Compare snapshots
        current_positions = {
            (p["symbol"], p["side"]): p
            for p in current_snapshot.normalized_jsonb
        }
        
        previous_positions = {
            (p["symbol"], p["side"]): p
            for p in previous_snapshot.normalized_jsonb
        }
        
        detected_signals = []
        
        # Detect OPEN signals (new positions)
        for key, position in current_positions.items():
            if key not in previous_positions:
                self._handle_open_signal(trader, position, current_snapshot)
                detected_signals.append("OPEN")
        
        # Detect SCALE_IN signals (quantity increase)
        for key, current_pos in current_positions.items():
            if key in previous_positions:
                previous_pos = previous_positions[key]
                if current_pos["quantity"] > previous_pos["quantity"] * 1.05:  # 5% threshold
                    self._handle_scale_in_signal(trader, current_pos, previous_pos, current_snapshot)
                    detected_signals.append("SCALE_IN")
        
        # Detect CLOSE signals (positions disappeared)
        for key, position in previous_positions.items():
            if key not in current_positions:
                self._handle_close_signal(trader, position, current_snapshot)
                detected_signals.append("CLOSE")
        
        return detected_signals
    
    def _get_previous_snapshot(
        self,
        trader: Trader,
        current_snapshot: PositionSnapshot,
    ) -> Optional[PositionSnapshot]:
        """
        Get the previous snapshot for a trader.
        
        Args:
            trader: Trader object
            current_snapshot: Current snapshot
        
        Returns:
            Previous PositionSnapshot or None
        """
        return (
            self.db.query(PositionSnapshot)
            .filter(
                and_(
                    PositionSnapshot.trader_id == trader.id,
                    PositionSnapshot.ts < current_snapshot.ts,
                )
            )
            .order_by(desc(PositionSnapshot.ts))
            .first()
        )
    
    def _detect_open_signals(self, trader: Trader, snapshot: PositionSnapshot) -> List[str]:
        """
        Detect OPEN signals from first snapshot (no previous snapshot).
        
        Args:
            trader: Trader object
            snapshot: Position snapshot
        
        Returns:
            List of detected signal types
        """
        detected_signals = []
        
        for position in snapshot.normalized_jsonb:
            self._handle_open_signal(trader, position, snapshot)
            detected_signals.append("OPEN")
        
        return detected_signals
    
    def _handle_open_signal(
        self,
        trader: Trader,
        position: dict,
        snapshot: PositionSnapshot,
    ) -> None:
        """
        Handle OPEN signal detection.
        
        Args:
            trader: Trader object
            position: Normalized position data
            snapshot: Position snapshot
        """
        symbol = position["symbol"]
        side = SignalSide[position["side"]]
        
        # Check if signal already exists (unique constraint)
        existing_signal = (
            self.db.query(Signal)
            .filter(
                and_(
                    Signal.trader_id == trader.id,
                    Signal.symbol == symbol,
                    Signal.side == side,
                    Signal.status == SignalStatus.ACTIVE,
                )
            )
            .first()
        )
        
        if existing_signal:
            logger.info(f"Active signal already exists for {trader.id}/{symbol}/{side}, skipping")
            return
        
        # Create signal
        signal = Signal(
            trader_id=trader.id,
            symbol=symbol,
            side=side,
            leverage=position["leverage"],
            margin_mode=position["margin_mode"],
            entry=position["entry_price"],
            status=SignalStatus.ACTIVE,
            opened_at=datetime.utcnow(),
            flags_jsonb={
                "tp1_hit": False,
                "tp2_hit": False,
                "tp3_hit": False,
                "sl_hit": False,
                "move_be": False,
                "trailing": False,
            },
        )
        
        self.db.add(signal)
        self.db.flush()  # Get signal.id
        
        # Create OPEN event
        event = SignalEvent(
            signal_id=signal.id,
            event_type=SignalEventType.OPEN,
            payload_jsonb=position,
            created_at=datetime.utcnow(),
        )
        
        self.db.add(event)
        self.db.commit()
        
        logger.info(f"Created OPEN signal {signal.id} for {trader.name}/{symbol}/{side}")
        
        # Create outbox event for Telegram
        event_key = generate_event_key("signal_open", signal.id, f"{symbol}_{side}")
        
        self.outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.SIGNAL_OPEN,
            payload={
                "symbol": symbol,
                "side": side.value,
                "entry": position["entry_price"],
                "leverage": position["leverage"],
                "quantity": position["quantity"],
            },
            trader_id=trader.id,
            signal_id=signal.id,
        )
    
    def _handle_scale_in_signal(
        self,
        trader: Trader,
        current_position: dict,
        previous_position: dict,
        snapshot: PositionSnapshot,
    ) -> None:
        """
        Handle SCALE_IN signal detection.
        
        Args:
            trader: Trader object
            current_position: Current normalized position data
            previous_position: Previous normalized position data
            snapshot: Position snapshot
        """
        symbol = current_position["symbol"]
        side = SignalSide[current_position["side"]]
        
        # Get active signal
        signal = (
            self.db.query(Signal)
            .filter(
                and_(
                    Signal.trader_id == trader.id,
                    Signal.symbol == symbol,
                    Signal.side == side,
                    Signal.status == SignalStatus.ACTIVE,
                )
            )
            .first()
        )
        
        if not signal:
            logger.warning(f"No active signal found for SCALE_IN {trader.id}/{symbol}/{side}")
            return
        
        # Calculate new average entry
        prev_qty = previous_position["quantity"]
        prev_entry = previous_position["entry_price"]
        new_qty = current_position["quantity"]
        new_entry = current_position["entry_price"]
        
        # Weighted average entry price
        avg_entry = ((prev_qty * prev_entry) + ((new_qty - prev_qty) * new_entry)) / new_qty
        
        # Update signal entry
        signal.entry = avg_entry
        
        # Create SCALE_IN event
        event = SignalEvent(
            signal_id=signal.id,
            event_type=SignalEventType.SCALE_IN,
            payload_jsonb={
                "previous_quantity": prev_qty,
                "new_quantity": new_qty,
                "previous_entry": prev_entry,
                "new_entry": new_entry,
                "avg_entry": avg_entry,
            },
            created_at=datetime.utcnow(),
        )
        
        self.db.add(event)
        self.db.commit()
        
        logger.info(f"Created SCALE_IN event for signal {signal.id}")
        
        # Create outbox event for Telegram
        event_key = generate_event_key("scale_in", signal.id, str(event.id))
        
        self.outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.TELEGRAM_SCALE_IN,
            payload={
                "new_entry": avg_entry,
                "new_quantity": new_qty,
            },
            trader_id=trader.id,
            signal_id=signal.id,
        )
    
    def _handle_close_signal(
        self,
        trader: Trader,
        position: dict,
        snapshot: PositionSnapshot,
    ) -> None:
        """
        Handle CLOSE signal detection.
        
        Args:
            trader: Trader object
            position: Normalized position data
            snapshot: Position snapshot
        """
        symbol = position["symbol"]
        side = SignalSide[position["side"]]
        
        # Get active signal
        signal = (
            self.db.query(Signal)
            .filter(
                and_(
                    Signal.trader_id == trader.id,
                    Signal.symbol == symbol,
                    Signal.side == side,
                    Signal.status == SignalStatus.ACTIVE,
                )
            )
            .first()
        )
        
        if not signal:
            logger.warning(f"No active signal found for CLOSE {trader.id}/{symbol}/{side}")
            return
        
        # Close signal
        signal.status = SignalStatus.CLOSED
        signal.closed_at = datetime.utcnow()
        
        # Create CLOSE event
        event = SignalEvent(
            signal_id=signal.id,
            event_type=SignalEventType.CLOSE,
            payload_jsonb={
                "close_price": position["mark_price"],
                "final_pnl": position["pnl"],
                "final_pnl_percent": position["pnl_percent"],
            },
            created_at=datetime.utcnow(),
        )
        
        self.db.add(event)
        self.db.commit()
        
        logger.info(f"Closed signal {signal.id}")
        
        # Create outbox event for Telegram
        event_key = generate_event_key("close", signal.id)
        
        self.outbox_service.create_event(
            event_key=event_key,
            event_type=OutboxEventType.TELEGRAM_CLOSE,
            payload={
                "close_price": position["mark_price"],
            },
            trader_id=trader.id,
            signal_id=signal.id,
        )
    
    def get_active_signals(self, trader: Trader) -> List[Signal]:
        """
        Get all active signals for a trader.
        
        Args:
            trader: Trader object
        
        Returns:
            List of active Signal objects
        """
        return (
            self.db.query(Signal)
            .filter(
                and_(
                    Signal.trader_id == trader.id,
                    Signal.status == SignalStatus.ACTIVE,
                )
            )
            .all()
        )
    
    def get_signal_by_id(self, signal_id: int) -> Optional[Signal]:
        """
        Get signal by ID.
        
        Args:
            signal_id: Signal ID
        
        Returns:
            Signal object or None
        """
        return self.db.query(Signal).filter(Signal.id == signal_id).first()
