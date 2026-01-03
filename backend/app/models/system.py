"""
System-level models for configuration and service monitoring.
"""
from sqlalchemy import Column, String, Text, Integer, DateTime, JSON, Index
from datetime import datetime
from app.models.base import BaseModel, TimestampMixin


class SystemSetting(BaseModel, TimestampMixin):
    """System-wide configuration settings (versioned)."""
    
    __tablename__ = "system_settings"
    
    key = Column(String(255), unique=True, nullable=False, index=True)
    value_json = Column(JSON, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    updated_by = Column(Integer, nullable=True)  # admin_id
    description = Column(Text, nullable=True)
    
    __table_args__ = (
        Index("ix_system_settings_key", "key"),
    )


class ServiceHeartbeat(BaseModel):
    """Service health monitoring and heartbeat tracking."""
    
    __tablename__ = "service_heartbeats"
    
    service_name = Column(String(100), unique=True, nullable=False, index=True)
    status = Column(String(50), nullable=False, default="UNKNOWN")  # HEALTHY, DEGRADED, DOWN, UNKNOWN
    last_heartbeat_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_error = Column(Text, nullable=True)
    meta_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        Index("ix_service_heartbeats_service_name", "service_name"),
        Index("ix_service_heartbeats_status", "status"),
    )
