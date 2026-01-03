"""
Telegram Dispatcher Worker

Processes outbox events and dispatches Telegram messages with retry logic.
"""
import time
import logging
from typing import Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.outbox_service import OutboxService
from app.services.telegram_service import TelegramService, MessageFormatter
from app.models.messaging import OutboxEvent, OutboxEventType
from app.models.trading import Signal, Trader
from app.models.plugins import TelegramTopic
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


class TelegramDispatcher:
    """Dispatcher for processing outbox events and sending Telegram messages."""
    
    def __init__(self, db: Session):
        """
        Initialize TelegramDispatcher.
        
        Args:
            db: Database session
        """
        self.db = db
        self.outbox_service = OutboxService(db)
        self.telegram_service = TelegramService(db)
        self.formatter = MessageFormatter()
    
    def process_event(self, event: OutboxEvent) -> None:
        """
        Process a single outbox event.
        
        Args:
            event: OutboxEvent to process
        
        Raises:
            Exception: On processing error
        """
        logger.info(f"Processing event {event.id}: {event.event_type}")
        
        # Route to appropriate handler based on event type
        if event.event_type == OutboxEventType.SIGNAL_OPEN:
            self._handle_signal_open(event)
        elif event.event_type == OutboxEventType.TELEGRAM_SCALE_IN:
            self._handle_scale_in(event)
        elif event.event_type == OutboxEventType.TELEGRAM_CLOSE:
            self._handle_close(event)
        elif event.event_type == OutboxEventType.TP1_HIT:
            self._handle_tp_hit(event, tp_level=1)
        elif event.event_type == OutboxEventType.TP2_HIT:
            self._handle_tp_hit(event, tp_level=2)
        elif event.event_type == OutboxEventType.TP3_HIT:
            self._handle_tp_hit(event, tp_level=3)
        elif event.event_type == OutboxEventType.SL_HIT:
            self._handle_sl_hit(event)
        elif event.event_type == OutboxEventType.MOVE_BE:
            self._handle_move_be(event)
        elif event.event_type == OutboxEventType.TRAIL_UPDATE:
            self._handle_trail_update(event)
        else:
            logger.warning(f"Unknown event type: {event.event_type}")
            raise ValueError(f"Unknown event type: {event.event_type}")
    
    def _get_signal_and_trader(self, event: OutboxEvent) -> tuple[Signal, Trader]:
        """
        Get signal and trader from event.
        
        Args:
            event: OutboxEvent
        
        Returns:
            Tuple of (Signal, Trader)
        
        Raises:
            ValueError: If signal or trader not found
        """
        if not event.signal_id:
            raise ValueError("Event has no signal_id")
        
        signal = self.db.query(Signal).filter(Signal.id == event.signal_id).first()
        if not signal:
            raise ValueError(f"Signal {event.signal_id} not found")
        
        trader = self.db.query(Trader).filter(Trader.id == signal.trader_id).first()
        if not trader:
            raise ValueError(f"Trader {signal.trader_id} not found")
        
        return signal, trader
    
    def _get_telegram_topic(self, trader: Trader) -> TelegramTopic:
        """
        Get Telegram topic for trader.
        
        Args:
            trader: Trader object
        
        Returns:
            TelegramTopic
        
        Raises:
            ValueError: If topic not found
        """
        topic = self.db.query(TelegramTopic).filter(
            TelegramTopic.trader_id == trader.id
        ).first()
        
        if not topic:
            raise ValueError(f"Telegram topic not found for trader {trader.id}")
        
        return topic
    
    def _handle_signal_open(self, event: OutboxEvent) -> None:
        """Handle SIGNAL_OPEN event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        # Format message
        message_text = self.formatter.format_signal_open(signal, trader)
        
        # Create inline keyboard
        buttons = self.formatter.create_signal_buttons(trader, signal)
        reply_markup = self.telegram_service.create_inline_keyboard(buttons)
        
        # Send message
        result = self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_markup=reply_markup,
        )
        
        # Store message for threading
        self.telegram_service.store_message(
            outbox_id=event.id,
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
            chat_id=topic.chat_id,
            thread_id=topic.thread_id,
            message_id=result["message_id"],
        )
        
        logger.info(f"Sent SIGNAL_OPEN message for signal {signal.id}")
    
    def _handle_scale_in(self, event: OutboxEvent) -> None:
        """Handle SCALE_IN event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        # Extract payload
        payload = event.payload_jsonb
        new_entry = payload.get("new_entry")
        new_quantity = payload.get("new_quantity")
        
        # Format message
        message_text = self.formatter.format_scale_in(signal, trader, new_entry, new_quantity)
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        result = self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        # Store message
        self.telegram_service.store_message(
            outbox_id=event.id,
            signal_id=signal.id,
            event_type="SCALE_IN",
            chat_id=topic.chat_id,
            thread_id=topic.thread_id,
            message_id=result["message_id"],
        )
        
        logger.info(f"Sent SCALE_IN message for signal {signal.id}")
    
    def _handle_tp_hit(self, event: OutboxEvent, tp_level: int) -> None:
        """Handle TP_HIT event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        # Extract payload
        payload = event.payload_jsonb
        price = payload.get("price")
        
        # Format message
        message_text = self.formatter.format_tp_hit(signal, trader, tp_level, price)
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        result = self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        # Store message
        self.telegram_service.store_message(
            outbox_id=event.id,
            signal_id=signal.id,
            event_type=f"TP{tp_level}_HIT",
            chat_id=topic.chat_id,
            thread_id=topic.thread_id,
            message_id=result["message_id"],
        )
        
        logger.info(f"Sent TP{tp_level}_HIT message for signal {signal.id}")
    
    def _handle_sl_hit(self, event: OutboxEvent) -> None:
        """Handle SL_HIT event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        # Extract payload
        payload = event.payload_jsonb
        price = payload.get("price")
        
        # Format message
        message_text = self.formatter.format_sl_hit(signal, trader, price)
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        result = self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        # Store message
        self.telegram_service.store_message(
            outbox_id=event.id,
            signal_id=signal.id,
            event_type="SL_HIT",
            chat_id=topic.chat_id,
            thread_id=topic.thread_id,
            message_id=result["message_id"],
        )
        
        logger.info(f"Sent SL_HIT message for signal {signal.id}")
    
    def _handle_close(self, event: OutboxEvent) -> None:
        """Handle CLOSE event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        # Extract payload
        payload = event.payload_jsonb
        close_price = payload.get("close_price")
        
        # Format message
        message_text = self.formatter.format_close(signal, trader, close_price)
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        result = self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        # Store message
        self.telegram_service.store_message(
            outbox_id=event.id,
            signal_id=signal.id,
            event_type="CLOSE",
            chat_id=topic.chat_id,
            thread_id=topic.thread_id,
            message_id=result["message_id"],
        )
        
        logger.info(f"Sent CLOSE message for signal {signal.id}")
    
    def _handle_move_be(self, event: OutboxEvent) -> None:
        """Handle MOVE_BE event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        message_text = f"""🔄 <b>تحريك وقف الخسارة / Move to Break-Even</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}

✅ تم تحريك وقف الخسارة إلى نقطة التعادل
✅ Stop loss moved to break-even

👤 <b>المتداول / Trader:</b> {trader.name}
"""
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        logger.info(f"Sent MOVE_BE message for signal {signal.id}")
    
    def _handle_trail_update(self, event: OutboxEvent) -> None:
        """Handle TRAIL_UPDATE event."""
        signal, trader = self._get_signal_and_trader(event)
        topic = self._get_telegram_topic(trader)
        
        payload = event.payload_jsonb
        new_sl = payload.get("new_sl")
        
        message_text = f"""📈 <b>تحديث الوقف المتحرك / Trailing Stop Update</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
🛑 <b>وقف الخسارة الجديد / New SL:</b> {new_sl}

👤 <b>المتداول / Trader:</b> {trader.name}
"""
        
        # Get original message for threading
        original_message = self.telegram_service.get_previous_message(
            signal_id=signal.id,
            event_type="SIGNAL_OPEN",
        )
        
        # Send message
        self.telegram_service.send_message(
            chat_id=topic.chat_id,
            text=message_text,
            thread_id=topic.thread_id,
            reply_to_message_id=original_message.message_id if original_message else None,
        )
        
        logger.info(f"Sent TRAIL_UPDATE message for signal {signal.id}")


@celery_app.task(name="telegram_dispatcher.process_outbox")
def process_outbox_task():
    """
    Celery task to process outbox events.
    
    Runs every 2 seconds (configured in celery_app.py).
    """
    db = next(get_db())
    
    try:
        outbox_service = OutboxService(db)
        dispatcher = TelegramDispatcher(db)
        
        # Claim events
        events = outbox_service.claim_events(batch_size=10)
        
        if not events:
            logger.debug("No events to process")
            return
        
        logger.info(f"Processing {len(events)} events")
        
        # Process each event
        for event in events:
            try:
                dispatcher.process_event(event)
                outbox_service.mark_sent(event)
            except Exception as e:
                error_message = f"{type(e).__name__}: {str(e)}"
                logger.error(f"Failed to process event {event.id}: {error_message}")
                outbox_service.mark_failed(event, error_message)
        
        # Log stats
        stats = outbox_service.get_stats()
        logger.info(f"Outbox stats: {stats}")
        
    except Exception as e:
        logger.error(f"Error in process_outbox_task: {e}", exc_info=True)
    finally:
        db.close()


@celery_app.task(name="telegram_dispatcher.release_stale_locks")
def release_stale_locks_task():
    """
    Celery task to release stale locks.
    
    Runs every 5 minutes (configured in celery_app.py).
    """
    db = next(get_db())
    
    try:
        outbox_service = OutboxService(db)
        count = outbox_service.release_stale_locks()
        
        if count > 0:
            logger.warning(f"Released {count} stale locks")
    except Exception as e:
        logger.error(f"Error in release_stale_locks_task: {e}", exc_info=True)
    finally:
        db.close()


# Manual processing function for testing
def process_outbox_once(batch_size: int = 10) -> dict:
    """
    Process outbox events once (for testing/debugging).
    
    Args:
        batch_size: Number of events to process
    
    Returns:
        Dictionary with processing results
    """
    db = next(get_db())
    
    try:
        outbox_service = OutboxService(db)
        dispatcher = TelegramDispatcher(db)
        
        events = outbox_service.claim_events(batch_size=batch_size)
        
        results = {
            "claimed": len(events),
            "sent": 0,
            "failed": 0,
            "errors": [],
        }
        
        for event in events:
            try:
                dispatcher.process_event(event)
                outbox_service.mark_sent(event)
                results["sent"] += 1
            except Exception as e:
                error_message = f"{type(e).__name__}: {str(e)}"
                outbox_service.mark_failed(event, error_message)
                results["failed"] += 1
                results["errors"].append({
                    "event_id": event.id,
                    "error": error_message,
                })
        
        results["stats"] = outbox_service.get_stats()
        
        return results
    finally:
        db.close()
