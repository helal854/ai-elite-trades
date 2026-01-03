"""
Admin Monitoring API Endpoints

Provides real-time monitoring data for the Admin Dashboard.
"""
import logging
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import require_admin
from app.services.monitoring_service import MonitoringService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/monitoring", tags=["admin-monitoring"])


@router.get("/heartbeats")
def get_all_heartbeats(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get all service heartbeats.
    
    Returns:
        Dictionary with heartbeats list
    """
    try:
        monitoring = MonitoringService(db)
        heartbeats = monitoring.get_all_heartbeats()
        
        return {
            "success": True,
            "data": heartbeats,
            "count": len(heartbeats),
        }
    
    except Exception as e:
        logger.error(f"Error getting heartbeats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/heartbeats/{service_name}")
def get_heartbeat_by_service(
    service_name: str,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get heartbeat for a specific service.
    
    Args:
        service_name: Name of the service
    
    Returns:
        Dictionary with heartbeat data
    """
    try:
        monitoring = MonitoringService(db)
        heartbeat = monitoring.get_heartbeat_by_service(service_name)
        
        if not heartbeat:
            raise HTTPException(status_code=404, detail=f"Service '{service_name}' not found")
        
        return {
            "success": True,
            "data": heartbeat,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting heartbeat for {service_name}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system-health")
def get_system_health(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get overall system health summary.
    
    Returns:
        Dictionary with system health data
    """
    try:
        monitoring = MonitoringService(db)
        health = monitoring.get_system_health_summary()
        
        return {
            "success": True,
            "data": health,
        }
    
    except Exception as e:
        logger.error(f"Error getting system health: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cache-stats")
def get_cache_stats(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get latest cache statistics.
    
    Returns:
        Dictionary with cache statistics
    """
    try:
        monitoring = MonitoringService(db)
        stats = monitoring.get_latest_cache_stats()
        
        if not stats:
            return {
                "success": True,
                "data": None,
                "message": "No cache statistics available",
            }
        
        return {
            "success": True,
            "data": stats,
        }
    
    except Exception as e:
        logger.error(f"Error getting cache stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cache-stats/history")
def get_cache_stats_history(
    hours: int = Query(24, ge=1, le=168, description="Number of hours to look back"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get cache statistics history.
    
    Args:
        hours: Number of hours to look back (1-168)
        limit: Maximum number of records (1-1000)
    
    Returns:
        Dictionary with cache statistics history
    """
    try:
        monitoring = MonitoringService(db)
        history = monitoring.get_cache_stats_history(hours=hours, limit=limit)
        
        return {
            "success": True,
            "data": history,
            "count": len(history),
        }
    
    except Exception as e:
        logger.error(f"Error getting cache stats history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cache-stats/trend")
def get_cache_hit_rate_trend(
    hours: int = Query(24, ge=1, le=168, description="Number of hours to analyze"),
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get cache hit rate trend over time.
    
    Args:
        hours: Number of hours to analyze (1-168)
    
    Returns:
        Dictionary with trend data
    """
    try:
        monitoring = MonitoringService(db)
        trend = monitoring.get_cache_hit_rate_trend(hours=hours)
        
        return {
            "success": True,
            "data": trend,
        }
    
    except Exception as e:
        logger.error(f"Error getting cache hit rate trend: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cache-stats/capture")
def capture_cache_snapshot(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Manually capture a cache statistics snapshot.
    
    Returns:
        Dictionary with captured snapshot
    """
    try:
        monitoring = MonitoringService(db)
        snapshot = monitoring.capture_cache_snapshot()
        
        if not snapshot:
            raise HTTPException(status_code=500, detail="Failed to capture cache snapshot")
        
        return {
            "success": True,
            "data": snapshot.to_dict(),
            "message": "Cache snapshot captured successfully",
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error capturing cache snapshot: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workers")
def get_worker_statistics(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get aggregated worker statistics.
    
    Returns:
        Dictionary with worker statistics
    """
    try:
        monitoring = MonitoringService(db)
        stats = monitoring.get_worker_statistics()
        
        return {
            "success": True,
            "data": stats,
        }
    
    except Exception as e:
        logger.error(f"Error getting worker statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard-summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
) -> Dict[str, Any]:
    """
    Get comprehensive dashboard summary with all monitoring data.
    
    Returns:
        Dictionary with dashboard summary
    """
    try:
        monitoring = MonitoringService(db)
        summary = monitoring.get_dashboard_summary()
        
        return {
            "success": True,
            "data": summary,
        }
    
    except Exception as e:
        logger.error(f"Error getting dashboard summary: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
