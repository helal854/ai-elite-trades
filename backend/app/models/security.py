"""
Security and authentication models.
"""
from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, JSON, Index, Enum
from datetime import datetime
import enum
from app.models.base import BaseModel, TimestampMixin


class AdminRole(str, enum.Enum):
    """Admin role enumeration."""
    OWNER = "OWNER"
    OPS = "OPS"
    FINANCE = "FINANCE"
    SUPPORT = "SUPPORT"


class Admin(BaseModel, TimestampMixin):
    """Admin users with RBAC roles."""
    
    __tablename__ = "admins"
    
    email = Column(String(320), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(AdminRole), nullable=False, default=AdminRole.SUPPORT)
    is_active = Column(Boolean, default=True, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index("ix_admins_email", "email"),
        Index("ix_admins_role", "role"),
        Index("ix_admins_is_active", "is_active"),
    )


class AuditLog(BaseModel):
    """Immutable audit log for all admin actions."""
    
    __tablename__ = "audit_logs"
    
    actor_admin_id = Column(Integer, nullable=False, index=True)
    action = Column(String(100), nullable=False)  # CREATE, UPDATE, DELETE, ENABLE, DISABLE, etc.
    entity_type = Column(String(100), nullable=False)  # TRADER, SIGNAL, PLUGIN, API, etc.
    entity_id = Column(String(100), nullable=True)
    before_json = Column(JSON, nullable=True)
    after_json = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    __table_args__ = (
        Index("ix_audit_logs_actor_admin_id", "actor_admin_id"),
        Index("ix_audit_logs_entity_type", "entity_type"),
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_action", "action"),
    )
