"""
Ingestion Worker

Orchestrates RapidAPI sync: traders + positions.
Runs every 60 seconds via Celery Beat.
"""
import logging
from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.services.rapidapi_service import RapidAPIService
from app.workers.celery_app import celery_app
from app.workers.utils import update_heartbeat
from app.workers.signal_engine import process_all_traders_task

logger = logging.getLogger(__name__)


@celery_app.task(name="ingestion.sync_traders_and_positions")
def sync_traders_and_positions_task() -> Dict[str, Any]:
    """
    Celery task to sync traders and positions from RapidAPI.
    
    Workflow:
    1. Sync traders from leaderboard
    2. Sync positions for all active traders
    3. Trigger signal detection engine
    
    Returns:
        Sync results dictionary
    """
    db = next(get_db())
    
    try:
        # Update heartbeat
        update_heartbeat(
            db,
            service_name="ingestion",
            status="running",
            meta={"step": "starting"},
        )
        
        # Initialize RapidAPI service
        # TODO: Get API key from external_apis table or environment
        rapidapi_key = settings.RAPIDAPI_KEY if hasattr(settings, 'RAPIDAPI_KEY') else None
        
        if not rapidapi_key:
            logger.error("RapidAPI key not configured")
            update_heartbeat(
                db,
                service_name="ingestion",
                status="error",
                meta={"error": "RapidAPI key not configured"},
            )
            return {
                "success": False,
                "error": "RapidAPI key not configured",
            }
        
        rapidapi_service = RapidAPIService(db, rapidapi_key)
        
        # Step 1: Sync traders
        logger.info("Syncing traders from leaderboard...")
        update_heartbeat(
            db,
            service_name="ingestion",
            status="running",
            meta={"step": "syncing_traders"},
        )
        
        traders_result = rapidapi_service.sync_traders(limit=100)
        
        if not traders_result.get("success"):
            logger.error(f"Failed to sync traders: {traders_result.get('error')}")
            update_heartbeat(
                db,
                service_name="ingestion",
                status="error",
                meta={"error": f"Failed to sync traders: {traders_result.get('error')}"},
            )
            return traders_result
        
        logger.info(
            f"Synced {traders_result['traders_synced']} traders: "
            f"{traders_result['traders_created']} created, "
            f"{traders_result['traders_updated']} updated"
        )
        
        # Step 2: Sync positions
        logger.info("Syncing positions for all active traders...")
        update_heartbeat(
            db,
            service_name="ingestion",
            status="running",
            meta={"step": "syncing_positions"},
        )
        
        positions_result = rapidapi_service.sync_all_positions()
        
        if not positions_result.get("success"):
            logger.error(f"Failed to sync positions: {positions_result.get('error')}")
            update_heartbeat(
                db,
                service_name="ingestion",
                status="error",
                meta={"error": f"Failed to sync positions: {positions_result.get('error')}"},
            )
            return positions_result
        
        logger.info(
            f"Synced positions for {positions_result['traders_processed']} traders, "
            f"created {positions_result['snapshots_created']} snapshots"
        )
        
        # Step 3: Trigger signal detection
        logger.info("Triggering signal detection engine...")
        update_heartbeat(
            db,
            service_name="ingestion",
            status="running",
            meta={"step": "triggering_signal_detection"},
        )
        
        # Trigger signal engine asynchronously
        process_all_traders_task.delay()
        
        # Update heartbeat with final results
        update_heartbeat(
            db,
            service_name="ingestion",
            status="running",
            meta={
                "step": "completed",
                "traders_synced": traders_result["traders_synced"],
                "snapshots_created": positions_result["snapshots_created"],
                "last_run": datetime.utcnow().isoformat(),
            },
        )
        
        return {
            "success": True,
            "traders_synced": traders_result["traders_synced"],
            "traders_created": traders_result["traders_created"],
            "traders_updated": traders_result["traders_updated"],
            "snapshots_created": positions_result["snapshots_created"],
            "signal_detection_triggered": True,
        }
    
    except Exception as e:
        logger.error(f"Error in sync_traders_and_positions_task: {e}", exc_info=True)
        
        # Update heartbeat with error
        update_heartbeat(
            db,
            service_name="ingestion",
            status="error",
            meta={"error": str(e)},
        )
        
        return {
            "success": False,
            "error": str(e),
        }
    
    finally:
        db.close()
