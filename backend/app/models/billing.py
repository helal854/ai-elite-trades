"""
Billing and subscription models: users, plans, orders, payments, subscriptions, invites.
"""
from sqlalchemy import (
    Column, String, Text, Float, Integer, DateTime, JSON, Index, 
    Enum, Boolean, ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.base import BaseModel, TimestampMixin


class User(BaseModel, TimestampMixin):
    """Telegram users (subscribers)."""
    
    __tablename__ = "users"
    
    telegram_user_id = Column(String(100), unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    language_code = Column(String(10), nullable=True)
    is_bot = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    orders = relationship("Order", back_populates="user")
    subscriptions = relationship("Subscription", back_populates="user")
    telegram_invites = relationship("TelegramInvite", back_populates="user")
    
    __table_args__ = (
        Index("ix_users_telegram_user_id", "telegram_user_id"),
    )


class Plan(BaseModel, TimestampMixin):
    """Subscription plans (Basic, Pro, VIP)."""
    
    __tablename__ = "plans"
    
    name = Column(String(100), nullable=False, index=True)
    name_ar = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    description_ar = Column(Text, nullable=True)
    price_usd = Column(Float, nullable=False)
    duration_days = Column(Integer, nullable=False)
    features_json = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    sort_order = Column(Integer, default=0, nullable=False)
    
    # Relationships
    orders = relationship("Order", back_populates="plan")
    
    __table_args__ = (
        Index("ix_plans_name", "name"),
        Index("ix_plans_is_active", "is_active"),
    )


class OrderStatus(str, enum.Enum):
    """Order status enumeration."""
    PENDING = "PENDING"
    PAID = "PAID"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class Order(BaseModel, TimestampMixin):
    """Orders for subscription purchases."""
    
    __tablename__ = "orders"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False, index=True)
    amount_usd = Column(Float, nullable=False)
    currency = Column(String(10), nullable=True)  # BTC, USDT
    payment_method = Column(String(50), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="orders")
    plan = relationship("Plan", back_populates="orders")
    nowpayments_invoices = relationship("NOWPaymentsInvoice", back_populates="order")
    
    __table_args__ = (
        Index("ix_orders_user_id", "user_id"),
        Index("ix_orders_plan_id", "plan_id"),
        Index("ix_orders_status", "status"),
        Index("ix_orders_created_at", "created_at"),
    )


class NOWPaymentsInvoice(BaseModel, TimestampMixin):
    """NOWPayments invoice tracking."""
    
    __tablename__ = "nowpayments_invoices"
    
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    invoice_id = Column(String(255), unique=True, nullable=False, index=True)
    invoice_url = Column(String(500), nullable=False)
    price_amount = Column(Float, nullable=False)
    price_currency = Column(String(10), nullable=False)
    pay_currency = Column(String(10), nullable=True)
    pay_amount = Column(Float, nullable=True)
    pay_address = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, index=True)
    created_at_nowpayments = Column(DateTime, nullable=True)
    updated_at_nowpayments = Column(DateTime, nullable=True)
    
    # Relationship
    order = relationship("Order", back_populates="nowpayments_invoices")
    payments = relationship("NOWPaymentsPayment", back_populates="invoice")
    
    __table_args__ = (
        Index("ix_nowpayments_invoices_order_id", "order_id"),
        Index("ix_nowpayments_invoices_invoice_id", "invoice_id"),
        Index("ix_nowpayments_invoices_status", "status"),
    )


class NOWPaymentsPayment(BaseModel, TimestampMixin):
    """NOWPayments payment webhook data."""
    
    __tablename__ = "nowpayments_payments"
    
    invoice_id = Column(Integer, ForeignKey("nowpayments_invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id = Column(String(255), unique=True, nullable=True, index=True)
    payment_status = Column(String(50), nullable=False, index=True)
    pay_amount = Column(Float, nullable=True)
    actually_paid = Column(Float, nullable=True)
    pay_currency = Column(String(10), nullable=True)
    raw_payload_jsonb = Column(JSON, nullable=False)
    signature_verified = Column(Boolean, default=False, nullable=False)
    
    # Relationship
    invoice = relationship("NOWPaymentsInvoice", back_populates="payments")
    
    __table_args__ = (
        Index("ix_nowpayments_payments_invoice_id", "invoice_id"),
        Index("ix_nowpayments_payments_payment_id", "payment_id"),
        Index("ix_nowpayments_payments_payment_status", "payment_status"),
    )


class SubscriptionStatus(str, enum.Enum):
    """Subscription status enumeration."""
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class Subscription(BaseModel, TimestampMixin):
    """User subscriptions with expiration tracking."""
    
    __tablename__ = "subscriptions"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="RESTRICT"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE, nullable=False, index=True)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    
    # Relationship
    user = relationship("User", back_populates="subscriptions")
    
    __table_args__ = (
        Index("ix_subscriptions_user_id", "user_id"),
        Index("ix_subscriptions_status", "status"),
        Index("ix_subscriptions_expires_at", "expires_at"),
    )


class TelegramInvite(BaseModel, TimestampMixin):
    """Telegram invite links for group access."""
    
    __tablename__ = "telegram_invites"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    invite_link = Column(String(500), nullable=False)
    member_limit = Column(Integer, default=1, nullable=False)
    expires_at = Column(DateTime, nullable=True, index=True)
    used_by_user_id = Column(Integer, nullable=True)
    used_at = Column(DateTime, nullable=True)
    is_revoked = Column(Boolean, default=False, nullable=False)
    
    # Relationship
    user = relationship("User", back_populates="telegram_invites")
    
    __table_args__ = (
        Index("ix_telegram_invites_user_id", "user_id"),
        Index("ix_telegram_invites_expires_at", "expires_at"),
    )
