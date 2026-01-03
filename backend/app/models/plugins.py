"""
Plugin system and external API management models.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, JSON, DateTime, Index, Enum, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.base import BaseModel, TimestampMixin


class PluginType(str, enum.Enum):
    """Plugin type enumeration."""
    DATA_SOURCE = "DATA_SOURCE"
    STRATEGY = "STRATEGY"
    NOTIFIER = "NOTIFIER"
    BILLING = "BILLING"
    ACCESS_CONTROL = "ACCESS_CONTROL"
    ANALYTICS = "ANALYTICS"


class Plugin(BaseModel, TimestampMixin):
    """Plugin configuration and management."""
    
    __tablename__ = "plugins"
    
    plugin_code = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(Enum(PluginType), nullable=False, index=True)
    is_enabled = Column(Boolean, default=False, nullable=False, index=True)
    config_json = Column(JSON, nullable=True)
    version = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    
    __table_args__ = (
        Index("ix_plugins_plugin_code", "plugin_code"),
        Index("ix_plugins_type", "type"),
        Index("ix_plugins_is_enabled", "is_enabled"),
    )


class AuthType(str, enum.Enum):
    """External API authentication type."""
    NONE = "NONE"
    API_KEY = "API_KEY"
    BEARER = "BEARER"
    BASIC = "BASIC"
    OAUTH2 = "OAUTH2"


class ExternalAPI(BaseModel, TimestampMixin):
    """External API configuration with encrypted secrets."""
    
    __tablename__ = "external_apis"
    
    name = Column(String(255), nullable=False, index=True)
    provider = Column(String(100), nullable=False)
    base_url = Column(String(500), nullable=False)
    auth_type = Column(Enum(AuthType), nullable=False, default=AuthType.NONE)
    headers_json = Column(JSON, nullable=True)
    secrets_encrypted = Column(Text, nullable=True)  # Fernet encrypted
    rate_limit_json = Column(JSON, nullable=True)
    timeout_sec = Column(Integer, default=30, nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Relationship
    endpoints = relationship("APIEndpoint", back_populates="api", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("ix_external_apis_name", "name"),
        Index("ix_external_apis_provider", "provider"),
        Index("ix_external_apis_is_enabled", "is_enabled"),
    )


class APIEndpoint(BaseModel, TimestampMixin):
    """API endpoint configuration for external APIs."""
    
    __tablename__ = "api_endpoints"
    
    api_id = Column(Integer, ForeignKey("external_apis.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    path = Column(String(500), nullable=False)
    method = Column(String(10), nullable=False, default="GET")  # GET, POST, PUT, DELETE
    query_schema_json = Column(JSON, nullable=True)
    body_schema_json = Column(JSON, nullable=True)
    is_enabled = Column(Boolean, default=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Relationship
    api = relationship("ExternalAPI", back_populates="endpoints")
    
    __table_args__ = (
        Index("ix_api_endpoints_api_id", "api_id"),
        Index("ix_api_endpoints_is_enabled", "is_enabled"),
    )
