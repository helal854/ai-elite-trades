"""
Worker Utilities

Helper functions for Celery workers.
"""
import logging
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.system import ServiceHeartbeat

logger = logging.getLogger(__name__)


def update_heartbeat(db: Session, service_name: str, status: str = "running", meta: Optional[dict] = None) -> None:
    """
    Update service heartbeat.
    
    Args:
        db: Database session
        service_name: Name of the service
        status: Service status (running, stopped, error)
        meta: Additional metadata
    """
    heartbeat = db.query(ServiceHeartbeat).filter(
        ServiceHeartbeat.service_name == service_name
    ).first()
    
    if heartbeat:
        heartbeat.status = status
        heartbeat.last_ping = datetime.utcnow()
        if meta:
            heartbeat.meta_json = meta
    else:
        heartbeat = ServiceHeartbeat(
            service_name=service_name,
            status=status,
            last_ping=datetime.utcnow(),
            meta_json=meta or {},
        )
        db.add(heartbeat)
    
    db.commit()
    logger.debug(f"Updated heartbeat for {service_name}: {status}")


def get_service_status(db: Session, service_name: str) -> Optional[dict]:
    """
    Get service status from heartbeat.
    
    Args:
        db: Database session
        service_name: Name of the service
    
    Returns:
        Dictionary with status info or None
    """
    heartbeat = db.query(ServiceHeartbeat).filter(
        ServiceHeartbeat.service_name == service_name
    ).first()
    
    if not heartbeat:
        return None
    
    return {
        "service_name": heartbeat.service_name,
        "status": heartbeat.status,
        "last_ping": heartbeat.last_ping.isoformat(),
        "meta": heartbeat.meta_json,
    }


def is_service_healthy(db: Session, service_name: str, timeout_seconds: int = 300) -> bool:
    """
    Check if service is healthy based on heartbeat.
    
    Args:
        db: Database session
        service_name: Name of the service
        timeout_seconds: Timeout in seconds (default: 5 minutes)
    
    Returns:
        True if service is healthy, False otherwise
    """
    heartbeat = db.query(ServiceHeartbeat).filter(
        ServiceHeartbeat.service_name == service_name
    ).first()
    
    if not heartbeat:
        return False
    
    if heartbeat.status != "running":
        return False
    
    # Check if last ping is within timeout
    time_since_ping = (datetime.utcnow() - heartbeat.last_ping).total_seconds()
    return time_since_ping < timeout_seconds
