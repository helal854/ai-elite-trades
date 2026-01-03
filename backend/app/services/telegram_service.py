"""
Telegram Service Layer

Handles Telegram bot operations including message sending, threading, and template rendering.
"""
from typing import Optional, Dict, Any
from datetime import datetime
import logging
from jinja2 import Template
import requests
from sqlalchemy.orm import Session

from app.models.messaging import TelegramMessage, OutboxEventType
from app.models.trading import Signal, Trader
from app.core.config import settings

logger = logging.getLogger(__name__)


class TelegramService:
    """Service for Telegram bot operations."""
    
    def __init__(self, db: Session):
        """
        Initialize TelegramService.
        
        Args:
            db: Database session
        """
        self.db = db
        self.bot_token = settings.telegram_bot_token
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.timeout = 30  # seconds
    
    def send_message(
        self,
        chat_id: str,
        text: str,
        thread_id: Optional[int] = None,
        reply_to_message_id: Optional[int] = None,
        parse_mode: str = "HTML",
        disable_web_page_preview: bool = True,
        reply_markup: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Send message to Telegram chat/topic.
        
        Args:
            chat_id: Telegram chat ID
            text: Message text
            thread_id: Forum topic thread ID (optional)
            reply_to_message_id: Message ID to reply to (optional)
            parse_mode: Parse mode (HTML, Markdown, MarkdownV2)
            disable_web_page_preview: Disable link previews
            reply_markup: Inline keyboard markup (optional)
        
        Returns:
            Telegram API response
        
        Raises:
            requests.RequestException: On API error
        """
        url = f"{self.base_url}/sendMessage"
        
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": disable_web_page_preview,
        }
        
        if thread_id:
            payload["message_thread_id"] = thread_id
        
        if reply_to_message_id:
            payload["reply_to_message_id"] = reply_to_message_id
        
        if reply_markup:
            payload["reply_markup"] = reply_markup
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        result = response.json()
        if not result.get("ok"):
            raise Exception(f"Telegram API error: {result.get('description')}")
        
        logger.info(f"Sent message to chat {chat_id}, thread {thread_id}")
        return result["result"]
    
    def create_forum_topic(
        self,
        chat_id: str,
        name: str,
        icon_color: Optional[int] = None,
        icon_custom_emoji_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new forum topic.
        
        Args:
            chat_id: Telegram chat ID
            name: Topic name
            icon_color: Topic icon color (0x6FB9F0, 0xFFD67E, etc.)
            icon_custom_emoji_id: Custom emoji ID for icon
        
        Returns:
            Telegram API response with thread_id
        
        Raises:
            requests.RequestException: On API error
        """
        url = f"{self.base_url}/createForumTopic"
        
        payload = {
            "chat_id": chat_id,
            "name": name,
        }
        
        if icon_color:
            payload["icon_color"] = icon_color
        
        if icon_custom_emoji_id:
            payload["icon_custom_emoji_id"] = icon_custom_emoji_id
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        result = response.json()
        if not result.get("ok"):
            raise Exception(f"Telegram API error: {result.get('description')}")
        
        logger.info(f"Created forum topic '{name}' in chat {chat_id}")
        return result["result"]
    
    def get_previous_message(
        self,
        signal_id: int,
        event_type: str,
    ) -> Optional[TelegramMessage]:
        """
        Get previous Telegram message for threading.
        
        Args:
            signal_id: Signal ID
            event_type: Event type to find (e.g., "SIGNAL_OPEN")
        
        Returns:
            TelegramMessage or None
        """
        return (
            self.db.query(TelegramMessage)
            .filter(
                TelegramMessage.signal_id == signal_id,
                TelegramMessage.event_type == event_type,
            )
            .order_by(TelegramMessage.sent_at.desc())
            .first()
        )
    
    def store_message(
        self,
        outbox_id: int,
        signal_id: int,
        event_type: str,
        chat_id: str,
        thread_id: int,
        message_id: int,
    ) -> TelegramMessage:
        """
        Store sent message for threading.
        
        Args:
            outbox_id: Outbox event ID
            signal_id: Signal ID
            event_type: Event type
            chat_id: Telegram chat ID
            thread_id: Forum topic thread ID
            message_id: Telegram message ID
        
        Returns:
            Created TelegramMessage
        """
        telegram_message = TelegramMessage(
            outbox_id=outbox_id,
            signal_id=signal_id,
            event_type=event_type,
            chat_id=chat_id,
            thread_id=thread_id,
            message_id=message_id,
            sent_at=datetime.utcnow(),
        )
        
        self.db.add(telegram_message)
        self.db.commit()
        self.db.refresh(telegram_message)
        
        logger.info(f"Stored Telegram message {message_id} for signal {signal_id}")
        return telegram_message
    
    def render_template(self, template_text: str, context: Dict[str, Any]) -> str:
        """
        Render Jinja2 template with context.
        
        Args:
            template_text: Template text with Jinja2 syntax
            context: Template context variables
        
        Returns:
            Rendered text
        
        Example:
            >>> template = "Symbol: {{ symbol }}, Side: {{ side }}"
            >>> context = {"symbol": "BTCUSDT", "side": "LONG"}
            >>> render_template(template, context)
            'Symbol: BTCUSDT, Side: LONG'
        """
        template = Template(template_text)
        return template.render(**context)
    
    def create_inline_keyboard(self, buttons: list) -> Dict:
        """
        Create inline keyboard markup.
        
        Args:
            buttons: List of button rows, each row is a list of buttons
                     Each button is a dict with 'text' and 'url' or 'callback_data'
        
        Returns:
            Inline keyboard markup dict
        
        Example:
            >>> buttons = [
            ...     [{"text": "Binance Profile", "url": "https://binance.com/..."}],
            ...     [{"text": "TradingView", "url": "https://tradingview.com/..."}],
            ... ]
            >>> create_inline_keyboard(buttons)
            {'inline_keyboard': [[{'text': 'Binance Profile', 'url': '...'}], ...]}
        """
        return {"inline_keyboard": buttons}


class MessageFormatter:
    """Formats trading signals into Telegram messages with emojis."""
    
    @staticmethod
    def format_signal_open(signal: Signal, trader: Trader) -> str:
        """
        Format SIGNAL_OPEN message.
        
        Args:
            signal: Signal object
            trader: Trader object
        
        Returns:
            Formatted HTML message
        """
        # Extract TP targets
        tp_targets = signal.tp_jsonb or {}
        tp1 = tp_targets.get("tp1", "N/A")
        tp2 = tp_targets.get("tp2", "N/A")
        tp3 = tp_targets.get("tp3", "N/A")
        
        # Format message with emojis
        message = f"""🔔 <b>إشارة جديدة / New Signal</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
⚡ <b>الرافعة / Leverage:</b> {signal.leverage}x
📍 <b>الدخول / Entry:</b> {signal.entry}

🎯 <b>أهداف الربح / Take Profit:</b>
  TP1: {tp1}
  TP2: {tp2}
  TP3: {tp3}

🛑 <b>وقف الخسارة / Stop Loss:</b> {signal.sl or 'N/A'}

👤 <b>المتداول / Trader:</b> {trader.name}
📈 <b>معدل الربح / Win Rate:</b> {trader.win_rate}%

⏰ <b>الوقت / Time:</b> {signal.opened_at.strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        return message
    
    @staticmethod
    def format_scale_in(signal: Signal, trader: Trader, new_entry: float, new_quantity: float) -> str:
        """
        Format SCALE_IN message.
        
        Args:
            signal: Signal object
            trader: Trader object
            new_entry: New entry price
            new_quantity: New position quantity
        
        Returns:
            Formatted HTML message
        """
        message = f"""♻️ <b>تعزيز الصفقة / Position Scale-In</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
⚡ <b>الرافعة / Leverage:</b> {signal.leverage}x

📍 <b>الدخول الجديد / New Entry:</b> {new_entry}
📦 <b>الحجم الجديد / New Size:</b> {new_quantity}

👤 <b>المتداول / Trader:</b> {trader.name}

⏰ <b>الوقت / Time:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        return message
    
    @staticmethod
    def format_tp_hit(signal: Signal, trader: Trader, tp_level: int, price: float) -> str:
        """
        Format TP_HIT message.
        
        Args:
            signal: Signal object
            trader: Trader object
            tp_level: TP level (1, 2, or 3)
            price: Price at which TP was hit
        
        Returns:
            Formatted HTML message
        """
        message = f"""✅ <b>تحقيق الهدف {tp_level} / TP{tp_level} Hit</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
💵 <b>السعر / Price:</b> {price}

👤 <b>المتداول / Trader:</b> {trader.name}

⏰ <b>الوقت / Time:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        return message
    
    @staticmethod
    def format_sl_hit(signal: Signal, trader: Trader, price: float) -> str:
        """
        Format SL_HIT message.
        
        Args:
            signal: Signal object
            trader: Trader object
            price: Price at which SL was hit
        
        Returns:
            Formatted HTML message
        """
        message = f"""🛑 <b>وقف الخسارة / Stop Loss Hit</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
💵 <b>السعر / Price:</b> {price}

👤 <b>المتداول / Trader:</b> {trader.name}

⏰ <b>الوقت / Time:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        return message
    
    @staticmethod
    def format_close(signal: Signal, trader: Trader, close_price: float) -> str:
        """
        Format CLOSE message.
        
        Args:
            signal: Signal object
            trader: Trader object
            close_price: Closing price
        
        Returns:
            Formatted HTML message
        """
        message = f"""✅ <b>إغلاق الصفقة / Position Closed</b>

💰 <b>العملة / Pair:</b> {signal.symbol}
📊 <b>الاتجاه / Direction:</b> {signal.side}
⚡ <b>الرافعة / Leverage:</b> {signal.leverage}x

📍 <b>الدخول / Entry:</b> {signal.entry}
💵 <b>الإغلاق / Close:</b> {close_price}

👤 <b>المتداول / Trader:</b> {trader.name}

⏰ <b>الوقت / Time:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        return message
    
    @staticmethod
    def create_signal_buttons(trader: Trader, signal: Signal) -> list:
        """
        Create inline keyboard buttons for signal message.
        
        Args:
            trader: Trader object
            signal: Signal object
        
        Returns:
            List of button rows
        """
        buttons = []
        
        # Binance profile button
        if trader.profile_url:
            buttons.append([{
                "text": "📊 Binance Profile",
                "url": trader.profile_url
            }])
        
        # TradingView chart button
        tradingview_url = f"https://www.tradingview.com/chart/?symbol=BINANCE:{signal.symbol}"
        buttons.append([{
            "text": "📈 TradingView Chart",
            "url": tradingview_url
        }])
        
        return buttons
