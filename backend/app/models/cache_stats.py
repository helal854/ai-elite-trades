"""
Cache Statistics model for monitoring Redis performance.
"""
from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, Index
from datetime import datetime
from app.models.base import BaseModel


class CacheStatistic(BaseModel):
    """Cache performance statistics snapshots."""
    
    __tablename__ = "cache_statistics"
    
    # Snapshot metadata
    snapshot_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    cache_type = Column(String(50), nullable=False, default="redis")  # redis, memcached, etc.
    
    # Hit/Miss statistics
    total_keys = Column(Integer, nullable=False, default=0)
    keyspace_hits = Column(Integer, nullable=False, default=0)
    keyspace_misses = Column(Integer, nullable=False, default=0)
    hit_rate_percent = Column(Float, nullable=False, default=0.0)
    
    # Memory statistics
    used_memory_bytes = Column(Integer, nullable=False, default=0)
    used_memory_human = Column(String(50), nullable=True)  # e.g., "12.5M"
    max_memory_bytes = Column(Integer, nullable=True)
    memory_fragmentation_ratio = Column(Float, nullable=True)
    
    # Connection statistics
    connected_clients = Column(Integer, nullable=False, default=0)
    blocked_clients = Column(Integer, nullable=False, default=0)
    
    # Operations statistics
    total_commands_processed = Column(Integer, nullable=False, default=0)
    instantaneous_ops_per_sec = Column(Integer, nullable=False, default=0)
    
    # Eviction statistics
    evicted_keys = Column(Integer, nullable=False, default=0)
    expired_keys = Column(Integer, nullable=False, default=0)
    
    # Additional metadata
    meta_json = Column(JSON, nullable=True)  # Store additional Redis INFO data
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        Index("ix_cache_statistics_snapshot_at", "snapshot_at"),
        Index("ix_cache_statistics_cache_type", "cache_type"),
    )
    
    @property
    def hit_rate(self) -> float:
        """Calculate hit rate from hits and misses."""
        total = self.keyspace_hits + self.keyspace_misses
        if total == 0:
            return 0.0
        return (self.keyspace_hits / total) * 100
    
    @property
    def miss_rate(self) -> float:
        """Calculate miss rate from hits and misses."""
        return 100.0 - self.hit_rate
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "id": self.id,
            "snapshot_at": self.snapshot_at.isoformat() if self.snapshot_at else None,
            "cache_type": self.cache_type,
            "total_keys": self.total_keys,
            "keyspace_hits": self.keyspace_hits,
            "keyspace_misses": self.keyspace_misses,
            "hit_rate_percent": self.hit_rate_percent,
            "used_memory_bytes": self.used_memory_bytes,
            "used_memory_human": self.used_memory_human,
            "max_memory_bytes": self.max_memory_bytes,
            "memory_fragmentation_ratio": self.memory_fragmentation_ratio,
            "connected_clients": self.connected_clients,
            "blocked_clients": self.blocked_clients,
            "total_commands_processed": self.total_commands_processed,
            "instantaneous_ops_per_sec": self.instantaneous_ops_per_sec,
            "evicted_keys": self.evicted_keys,
            "expired_keys": self.expired_keys,
            "meta_json": self.meta_json,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
