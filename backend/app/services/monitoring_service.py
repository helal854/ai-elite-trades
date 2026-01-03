"""
Monitoring Service

Aggregates service heartbeat and cache statistics data for the Admin Dashboard.
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.system import ServiceHeartbeat
from app.models.cache_stats import CacheStatistic
from app.services.redis_cache import cache

logger = logging.getLogger(__name__)


class MonitoringService:
    """Service for monitoring system health and performance."""
    
    def __init__(self, db: Session):
        """
        Initialize monitoring service.
        
        Args:
            db: Database session
        """
        self.db = db
    
    # Service Heartbeat Methods
    
    def get_all_heartbeats(self) -> List[Dict[str, Any]]:
        """
        Get all service heartbeats with current status.
        
        Returns:
            List of heartbeat dictionaries
        """
        heartbeats = self.db.query(ServiceHeartbeat).all()
        
        result = []
        for hb in heartbeats:
            result.append({
                "id": hb.id,
                "service_name": hb.service_name,
                "status": hb.status,
                "last_heartbeat_at": hb.last_heartbeat_at.isoformat() if hb.last_heartbeat_at else None,
                "last_error": hb.last_error,
                "meta_json": hb.meta_json,
                "created_at": hb.created_at.isoformat() if hb.created_at else None,
                "updated_at": hb.updated_at.isoformat() if hb.updated_at else None,
                "is_healthy": self._is_service_healthy(hb),
                "uptime_seconds": self._calculate_uptime(hb),
            })
        
        return result
    
    def get_heartbeat_by_service(self, service_name: str) -> Optional[Dict[str, Any]]:
        """
        Get heartbeat for a specific service.
        
        Args:
            service_name: Name of the service
        
        Returns:
            Heartbeat dictionary or None
        """
        hb = self.db.query(ServiceHeartbeat).filter(
            ServiceHeartbeat.service_name == service_name
        ).first()
        
        if not hb:
            return None
        
        return {
            "id": hb.id,
            "service_name": hb.service_name,
            "status": hb.status,
            "last_heartbeat_at": hb.last_heartbeat_at.isoformat() if hb.last_heartbeat_at else None,
            "last_error": hb.last_error,
            "meta_json": hb.meta_json,
            "created_at": hb.created_at.isoformat() if hb.created_at else None,
            "updated_at": hb.updated_at.isoformat() if hb.updated_at else None,
            "is_healthy": self._is_service_healthy(hb),
            "uptime_seconds": self._calculate_uptime(hb),
        }
    
    def get_system_health_summary(self) -> Dict[str, Any]:
        """
        Get overall system health summary.
        
        Returns:
            Summary dictionary with counts and status
        """
        heartbeats = self.db.query(ServiceHeartbeat).all()
        
        total_services = len(heartbeats)
        healthy_services = sum(1 for hb in heartbeats if self._is_service_healthy(hb))
        degraded_services = sum(1 for hb in heartbeats if hb.status == "DEGRADED")
        down_services = sum(1 for hb in heartbeats if not self._is_service_healthy(hb))
        
        # Determine overall system status
        if down_services > 0:
            overall_status = "DOWN"
        elif degraded_services > 0:
            overall_status = "DEGRADED"
        elif healthy_services == total_services:
            overall_status = "HEALTHY"
        else:
            overall_status = "UNKNOWN"
        
        return {
            "overall_status": overall_status,
            "total_services": total_services,
            "healthy_services": healthy_services,
            "degraded_services": degraded_services,
            "down_services": down_services,
            "last_updated": datetime.utcnow().isoformat(),
        }
    
    def _is_service_healthy(self, heartbeat: ServiceHeartbeat) -> bool:
        """
        Check if a service is healthy based on heartbeat.
        
        Args:
            heartbeat: ServiceHeartbeat instance
        
        Returns:
            True if healthy, False otherwise
        """
        if heartbeat.status == "DOWN":
            return False
        
        # Check if heartbeat is stale (no update in last 5 minutes)
        if heartbeat.last_heartbeat_at:
            time_since_heartbeat = datetime.utcnow() - heartbeat.last_heartbeat_at
            if time_since_heartbeat > timedelta(minutes=5):
                return False
        
        return heartbeat.status in ["HEALTHY", "running"]
    
    def _calculate_uptime(self, heartbeat: ServiceHeartbeat) -> int:
        """
        Calculate service uptime in seconds.
        
        Args:
            heartbeat: ServiceHeartbeat instance
        
        Returns:
            Uptime in seconds
        """
        if heartbeat.created_at:
            uptime = datetime.utcnow() - heartbeat.created_at
            return int(uptime.total_seconds())
        return 0
    
    # Cache Statistics Methods
    
    def get_latest_cache_stats(self) -> Optional[Dict[str, Any]]:
        """
        Get the latest cache statistics snapshot.
        
        Returns:
            Cache statistics dictionary or None
        """
        stats = self.db.query(CacheStatistic).order_by(
            desc(CacheStatistic.snapshot_at)
        ).first()
        
        if not stats:
            return None
        
        return stats.to_dict()
    
    def get_cache_stats_history(
        self,
        hours: int = 24,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Get cache statistics history for the last N hours.
        
        Args:
            hours: Number of hours to look back
            limit: Maximum number of records to return
        
        Returns:
            List of cache statistics dictionaries
        """
        since = datetime.utcnow() - timedelta(hours=hours)
        
        stats_list = self.db.query(CacheStatistic).filter(
            CacheStatistic.snapshot_at >= since
        ).order_by(
            desc(CacheStatistic.snapshot_at)
        ).limit(limit).all()
        
        return [stats.to_dict() for stats in stats_list]
    
    def get_cache_hit_rate_trend(self, hours: int = 24) -> Dict[str, Any]:
        """
        Get cache hit rate trend over time.
        
        Args:
            hours: Number of hours to analyze
        
        Returns:
            Trend data with timestamps and hit rates
        """
        since = datetime.utcnow() - timedelta(hours=hours)
        
        stats_list = self.db.query(CacheStatistic).filter(
            CacheStatistic.snapshot_at >= since
        ).order_by(
            CacheStatistic.snapshot_at
        ).all()
        
        if not stats_list:
            return {
                "timestamps": [],
                "hit_rates": [],
                "average_hit_rate": 0.0,
                "min_hit_rate": 0.0,
                "max_hit_rate": 0.0,
            }
        
        timestamps = [stats.snapshot_at.isoformat() for stats in stats_list]
        hit_rates = [stats.hit_rate_percent for stats in stats_list]
        
        return {
            "timestamps": timestamps,
            "hit_rates": hit_rates,
            "average_hit_rate": sum(hit_rates) / len(hit_rates) if hit_rates else 0.0,
            "min_hit_rate": min(hit_rates) if hit_rates else 0.0,
            "max_hit_rate": max(hit_rates) if hit_rates else 0.0,
        }
    
    def capture_cache_snapshot(self) -> Optional[CacheStatistic]:
        """
        Capture current cache statistics and store in database.
        
        Returns:
            Created CacheStatistic instance or None
        """
        try:
            # Get Redis INFO stats
            info = cache.redis_client.info()
            
            # Get keyspace info
            keyspace_info = cache.redis_client.info("keyspace")
            total_keys = 0
            if "db0" in keyspace_info:
                db0 = keyspace_info["db0"]
                total_keys = db0.get("keys", 0)
            
            # Calculate hit rate
            hits = info.get("keyspace_hits", 0)
            misses = info.get("keyspace_misses", 0)
            total_ops = hits + misses
            hit_rate = (hits / total_ops * 100) if total_ops > 0 else 0.0
            
            # Create snapshot
            snapshot = CacheStatistic(
                snapshot_at=datetime.utcnow(),
                cache_type="redis",
                total_keys=total_keys,
                keyspace_hits=hits,
                keyspace_misses=misses,
                hit_rate_percent=hit_rate,
                used_memory_bytes=info.get("used_memory", 0),
                used_memory_human=info.get("used_memory_human", "0B"),
                max_memory_bytes=info.get("maxmemory", 0),
                memory_fragmentation_ratio=info.get("mem_fragmentation_ratio", 1.0),
                connected_clients=info.get("connected_clients", 0),
                blocked_clients=info.get("blocked_clients", 0),
                total_commands_processed=info.get("total_commands_processed", 0),
                instantaneous_ops_per_sec=info.get("instantaneous_ops_per_sec", 0),
                evicted_keys=info.get("evicted_keys", 0),
                expired_keys=info.get("expired_keys", 0),
                meta_json={
                    "redis_version": info.get("redis_version"),
                    "uptime_in_seconds": info.get("uptime_in_seconds"),
                    "role": info.get("role"),
                },
            )
            
            self.db.add(snapshot)
            self.db.commit()
            self.db.refresh(snapshot)
            
            logger.info(f"Captured cache snapshot: {total_keys} keys, {hit_rate:.2f}% hit rate")
            return snapshot
        
        except Exception as e:
            logger.error(f"Error capturing cache snapshot: {e}", exc_info=True)
            self.db.rollback()
            return None
    
    # Worker Statistics Methods
    
    def get_worker_statistics(self) -> Dict[str, Any]:
        """
        Get aggregated worker statistics from heartbeats.
        
        Returns:
            Worker statistics dictionary
        """
        workers = [
            "ingestion",
            "signal_engine",
            "market_data",
            "gpt_decision",
            "trade_monitor",
            "telegram_dispatcher",
        ]
        
        worker_stats = []
        for worker_name in workers:
            hb = self.get_heartbeat_by_service(worker_name)
            if hb:
                worker_stats.append({
                    "name": worker_name,
                    "status": hb["status"],
                    "is_healthy": hb["is_healthy"],
                    "last_heartbeat": hb["last_heartbeat_at"],
                    "meta": hb["meta_json"],
                })
        
        return {
            "workers": worker_stats,
            "total_workers": len(workers),
            "healthy_workers": sum(1 for w in worker_stats if w["is_healthy"]),
        }
    
    # Dashboard Summary Methods
    
    def get_dashboard_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive dashboard summary with all monitoring data.
        
        Returns:
            Dashboard summary dictionary
        """
        return {
            "system_health": self.get_system_health_summary(),
            "cache_stats": self.get_latest_cache_stats(),
            "worker_stats": self.get_worker_statistics(),
            "timestamp": datetime.utcnow().isoformat(),
        }
