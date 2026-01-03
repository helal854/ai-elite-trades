"""
Signal Engine Worker

Detects OPEN, SCALE-IN, and CLOSE signals from position snapshots.
Runs after ingestion worker creates new snapshots.
"""
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.trading import Trader, PositionSnapshot, TraderStatus
from app.models.system import ServiceHeartbeat
from app.services.signal_detection_service import SignalDetectionService
from app.workers.celery_app import celery_app
from app.workers.utils import update_heartbeat

logger = logging.getLogger(__name__)


class SignalEngine:
    """Signal detection engine."""
    
    def __init__(self, db: Session):
        """
        Initialize SignalEngine.
        
        Args:
            db: Database session
        """
        self.db = db
        self.detection_service = SignalDetectionService(db)
    
    def process_trader_snapshots(self, trader_id: int) -> Dict[str, Any]:
        """
        Process snapshots for a single trader and detect signals.
        
        Args:
            trader_id: Trader ID
        
        Returns:
            Processing results dictionary
        """
        trader = self.db.query(Trader).filter(Trader.id == trader_id).first()
        
        if not trader:
            logger.error(f"Trader {trader_id} not found")
            return {
                "success": False,
                "error": "Trader not found",
            }
        
        if trader.status != TraderStatus.ACTIVE:
            logger.info(f"Trader {trader_id} is not active, skipping")
            return {
                "success": True,
                "skipped": True,
                "reason": "Trader not active",
            }
        
        # Get latest snapshot
        latest_snapshot = (
            self.db.query(PositionSnapshot)
            .filter(PositionSnapshot.trader_id == trader_id)
            .order_by(PositionSnapshot.ts.desc())
            .first()
        )
        
        if not latest_snapshot:
            logger.info(f"No snapshots found for trader {trader_id}")
            return {
                "success": True,
                "signals_detected": [],
            }
        
        # Detect signals
        try:
            detected_signals = self.detection_service.detect_signals(trader, latest_snapshot)
            
            logger.info(
                f"Processed trader {trader.name} (ID: {trader_id}): "
                f"detected {len(detected_signals)} signals"
            )
            
            return {
                "success": True,
                "trader_id": trader_id,
                "trader_name": trader.name,
                "snapshot_id": latest_snapshot.id,
                "signals_detected": detected_signals,
            }
        
        except Exception as e:
            logger.error(f"Error processing trader {trader_id}: {e}", exc_info=True)
            return {
                "success": False,
                "trader_id": trader_id,
                "error": str(e),
            }
    
    def process_all_traders(self) -> Dict[str, Any]:
        """
        Process all active traders and detect signals.
        
        Returns:
            Processing results dictionary
        """
        # Get all active traders
        traders = (
            self.db.query(Trader)
            .filter(Trader.status == TraderStatus.ACTIVE)
            .all()
        )
        
        if not traders:
            logger.info("No active traders found")
            return {
                "success": True,
                "traders_processed": 0,
                "signals_detected": 0,
            }
        
        results = []
        total_signals = 0
        
        for trader in traders:
            result = self.process_trader_snapshots(trader.id)
            results.append(result)
            
            if result.get("success") and "signals_detected" in result:
                total_signals += len(result["signals_detected"])
        
        logger.info(
            f"Processed {len(traders)} traders, detected {total_signals} total signals"
        )
        
        return {
            "success": True,
            "traders_processed": len(traders),
            "signals_detected": total_signals,
            "results": results,
        }


@celery_app.task(name="signal_engine.process_trader")
def process_trader_task(trader_id: int) -> Dict[str, Any]:
    """
    Celery task to process a single trader's snapshots.
    
    Args:
        trader_id: Trader ID
    
    Returns:
        Processing results
    """
    db = next(get_db())
    
    try:
        # Update heartbeat
        update_heartbeat(
            db,
            service_name="signal_engine",
            status="running",
            meta={"trader_id": trader_id},
        )
        
        # Process trader
        engine = SignalEngine(db)
        result = engine.process_trader_snapshots(trader_id)
        
        return result
    
    except Exception as e:
        logger.error(f"Error in process_trader_task for trader {trader_id}: {e}", exc_info=True)
        
        # Update heartbeat with error
        update_heartbeat(
            db,
            service_name="signal_engine",
            status="error",
            meta={"trader_id": trader_id, "error": str(e)},
        )
        
        return {
            "success": False,
            "trader_id": trader_id,
            "error": str(e),
        }
    
    finally:
        db.close()


@celery_app.task(name="signal_engine.process_all")
def process_all_traders_task() -> Dict[str, Any]:
    """
    Celery task to process all active traders.
    
    This task is triggered by the ingestion worker after syncing traders.
    
    Returns:
        Processing results
    """
    db = next(get_db())
    
    try:
        # Update heartbeat
        update_heartbeat(
            db,
            service_name="signal_engine",
            status="running",
        )
        
        # Process all traders
        engine = SignalEngine(db)
        result = engine.process_all_traders()
        
        # Update heartbeat with results
        update_heartbeat(
            db,
            service_name="signal_engine",
            status="running",
            meta={
                "traders_processed": result.get("traders_processed", 0),
                "signals_detected": result.get("signals_detected", 0),
                "last_run": datetime.utcnow().isoformat(),
            },
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Error in process_all_traders_task: {e}", exc_info=True)
        
        # Update heartbeat with error
        update_heartbeat(
            db,
            service_name="signal_engine",
            status="error",
            meta={"error": str(e)},
        )
        
        return {
            "success": False,
            "error": str(e),
        }
    
    finally:
        db.close()


# Manual processing function for testing
def process_signals_once(trader_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Manually process signals for testing.
    
    Args:
        trader_id: Optional trader ID to process (if None, processes all)
    
    Returns:
        Processing results
    """
    db = next(get_db())
    
    try:
        engine = SignalEngine(db)
        
        if trader_id:
            result = engine.process_trader_snapshots(trader_id)
        else:
            result = engine.process_all_traders()
        
        return result
    
    finally:
        db.close()


# Celery Beat schedule (triggered by ingestion worker, not on a fixed schedule)
# The ingestion worker will call process_all_traders_task() after syncing
