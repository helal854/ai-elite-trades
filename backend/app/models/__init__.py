"""
Database models package.
Exports all models for Alembic migrations and application use.
"""
from app.models.base import Base, BaseModel, TimestampMixin
from app.models.system import SystemSetting, ServiceHeartbeat
from app.models.cache_stats import CacheStatistic
from app.models.security import Admin, AdminRole, AuditLog
from app.models.plugins import Plugin, PluginType, ExternalAPI, APIEndpoint, AuthType
from app.models.trading import (
    Trader, TraderStatus,
    TelegramTopic,
    PositionSnapshot,
    Signal, SignalStatus, SignalSide,
    SignalEvent, SignalEventType,
    MarketSnapshot,
    AIDecision
)
from app.models.messaging import (
    OutboxEvent, OutboxStatus, OutboxEventType,
    TelegramMessage,
    MessageTemplate
)
from app.models.billing import (
    User,
    Plan,
    Order, OrderStatus,
    NOWPaymentsInvoice,
    NOWPaymentsPayment,
    Subscription, SubscriptionStatus,
    TelegramInvite
)

__all__ = [
    "Base", "BaseModel", "TimestampMixin",
    "SystemSetting", "ServiceHeartbeat", "CacheStatistic",
    "Admin", "AdminRole", "AuditLog",
    "Plugin", "PluginType", "ExternalAPI", "APIEndpoint", "AuthType",
    "Trader", "TraderStatus", "TelegramTopic", "PositionSnapshot",
    "Signal", "SignalStatus", "SignalSide", "SignalEvent", "SignalEventType",
    "MarketSnapshot", "AIDecision",
    "OutboxEvent", "OutboxStatus", "OutboxEventType", "TelegramMessage", "MessageTemplate",
    "User", "Plan", "Order", "OrderStatus",
    "NOWPaymentsInvoice", "NOWPaymentsPayment",
    "Subscription", "SubscriptionStatus", "TelegramInvite",
]
