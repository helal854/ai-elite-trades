"""
GPT Decision Worker

Evaluates pending signals using TA prefilter + GPT-4o gate.
Only signals with confidence >= 0.85 are approved.
"""
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.workers.celery_app import celery_app
from app.core.database import get_db
from app.models.trading import Signal, SignalStatus, AIDecision, Trader
from app.models.system import ServiceHeartbeat
from app.services.ta_prefilter_service import TAPrefilterService
from app.services.gpt_service import GPTService
from app.workers.utils import update_heartbeat

logger = logging.getLogger(__name__)


@celery_app.task(name="gpt_decision.evaluate_pending_signals")
def evaluate_pending_signals_task():
    """
    Evaluate pending signals with TA + GPT pipeline.
    
    Runs periodically to process signals that passed signal detection
    but haven't been evaluated yet.
    """
    db = next(get_db())
    
    try:
        logger.info("Starting GPT decision evaluation")
        
        # Update heartbeat
        update_heartbeat(db, "gpt_decision", "HEALTHY")
        
        # Get pending signals (status = PENDING, no AI decision yet)
        pending_signals = db.query(Signal).filter(
            and_(
                Signal.status == SignalStatus.PENDING,
                ~Signal.ai_decisions.any()  # No AI decision exists
            )
        ).limit(10).all()  # Process in batches of 10
        
        if not pending_signals:
            logger.info("No pending signals to evaluate")
            return {
                "processed": 0,
                "approved": 0,
                "rejected": 0,
            }
        
        logger.info(f"Found {len(pending_signals)} pending signals to evaluate")
        
        # Initialize services
        ta_service = TAPrefilterService(db)
        gpt_service = GPTService(db)
        
        # Process each signal
        approved_count = 0
        rejected_count = 0
        
        for signal in pending_signals:
            try:
                result = evaluate_signal(db, signal, ta_service, gpt_service)
                
                if result["approved"]:
                    approved_count += 1
                else:
                    rejected_count += 1
            
            except Exception as e:
                logger.error(f"Error evaluating signal {signal.id}: {e}", exc_info=True)
                rejected_count += 1
        
        logger.info(
            f"GPT decision evaluation complete: "
            f"{approved_count} approved, {rejected_count} rejected"
        )
        
        return {
            "processed": len(pending_signals),
            "approved": approved_count,
            "rejected": rejected_count,
        }
    
    except Exception as e:
        logger.error(f"Error in GPT decision worker: {e}", exc_info=True)
        update_heartbeat(db, "gpt_decision", "DEGRADED", str(e))
        raise
    
    finally:
        db.close()


def evaluate_signal(
    db: Session,
    signal: Signal,
    ta_service: TAPrefilterService,
    gpt_service: GPTService,
) -> dict:
    """
    Evaluate a single signal through TA + GPT pipeline.
    
    Args:
        db: Database session
        signal: Signal to evaluate
        ta_service: TA prefilter service
        gpt_service: GPT service
    
    Returns:
        Evaluation result dict
    """
    logger.info(f"Evaluating signal {signal.id} ({signal.symbol} {signal.side.value})")
    
    # Get trader
    trader = db.query(Trader).filter(Trader.id == signal.trader_id).first()
    if not trader:
        logger.error(f"Trader not found for signal {signal.id}")
        return _reject_signal(db, signal, "Trader not found", 0.0, {})
    
    # Step 1: TA Prefilter
    logger.info(f"Running TA prefilter for signal {signal.id}")
    ta_passed, ta_results = ta_service.evaluate_signal(signal)
    
    if not ta_passed:
        logger.info(f"Signal {signal.id} failed TA prefilter: {ta_results.get('reason')}")
        return _reject_signal(
            db,
            signal,
            f"TA prefilter failed: {ta_results.get('reason')}",
            0.0,
            ta_results,
        )
    
    logger.info(f"Signal {signal.id} passed TA prefilter")
    
    # Step 2: GPT-4o Gate
    logger.info(f"Running GPT-4o evaluation for signal {signal.id}")
    approved, confidence, gpt_results = gpt_service.evaluate_signal(
        signal,
        trader,
        ta_results,
    )
    
    if approved:
        logger.info(
            f"Signal {signal.id} APPROVED by GPT "
            f"(confidence: {confidence:.2f})"
        )
        return _approve_signal(db, signal, confidence, ta_results, gpt_results)
    else:
        logger.info(
            f"Signal {signal.id} REJECTED by GPT "
            f"(confidence: {confidence:.2f})"
        )
        return _reject_signal(
            db,
            signal,
            gpt_results.get("reasoning", "GPT rejected"),
            confidence,
            {**ta_results, **gpt_results},
        )


def _approve_signal(
    db: Session,
    signal: Signal,
    confidence: float,
    ta_results: dict,
    gpt_results: dict,
) -> dict:
    """
    Approve signal and create AI decision record.
    
    Args:
        db: Database session
        signal: Signal to approve
        confidence: GPT confidence score
        ta_results: TA prefilter results
        gpt_results: GPT evaluation results
    
    Returns:
        Result dict
    """
    try:
        # Update signal status
        signal.status = SignalStatus.APPROVED
        signal.updated_at = datetime.utcnow()
        
        # Create AI decision record
        ai_decision = AIDecision(
            signal_id=signal.id,
            decision="APPROVE",
            confidence=confidence,
            ta_passed=True,
            ta_results_jsonb=ta_results,
            gpt_reasoning=gpt_results.get("reasoning"),
            gpt_raw_response_jsonb=gpt_results,
            evaluated_at=datetime.utcnow(),
        )
        
        db.add(ai_decision)
        db.commit()
        
        logger.info(f"Signal {signal.id} approved and saved to database")
        
        return {
            "signal_id": signal.id,
            "approved": True,
            "confidence": confidence,
            "ta_results": ta_results,
            "gpt_results": gpt_results,
        }
    
    except Exception as e:
        logger.error(f"Error approving signal {signal.id}: {e}", exc_info=True)
        db.rollback()
        raise


def _reject_signal(
    db: Session,
    signal: Signal,
    reason: str,
    confidence: float,
    results: dict,
) -> dict:
    """
    Reject signal and create AI decision record.
    
    Args:
        db: Database session
        signal: Signal to reject
        reason: Rejection reason
        confidence: GPT confidence score (if available)
        results: Combined TA + GPT results
    
    Returns:
        Result dict
    """
    try:
        # Update signal status
        signal.status = SignalStatus.REJECTED
        signal.updated_at = datetime.utcnow()
        
        # Determine if TA passed
        ta_passed = results.get("passed", False)
        
        # Create AI decision record
        ai_decision = AIDecision(
            signal_id=signal.id,
            decision="REJECT",
            confidence=confidence,
            ta_passed=ta_passed,
            ta_results_jsonb=results.get("checks", {}),
            gpt_reasoning=reason,
            gpt_raw_response_jsonb=results,
            evaluated_at=datetime.utcnow(),
        )
        
        db.add(ai_decision)
        db.commit()
        
        logger.info(f"Signal {signal.id} rejected: {reason}")
        
        return {
            "signal_id": signal.id,
            "approved": False,
            "confidence": confidence,
            "reason": reason,
            "results": results,
        }
    
    except Exception as e:
        logger.error(f"Error rejecting signal {signal.id}: {e}", exc_info=True)
        db.rollback()
        raise


# Manual evaluation endpoint (for testing/debugging)
@celery_app.task(name="gpt_decision.evaluate_signal_by_id")
def evaluate_signal_by_id_task(signal_id: int):
    """
    Manually evaluate a specific signal by ID.
    
    Args:
        signal_id: Signal ID to evaluate
    
    Returns:
        Evaluation result
    """
    db = next(get_db())
    
    try:
        signal = db.query(Signal).filter(Signal.id == signal_id).first()
        
        if not signal:
            return {"error": f"Signal {signal_id} not found"}
        
        ta_service = TAPrefilterService(db)
        gpt_service = GPTService(db)
        
        result = evaluate_signal(db, signal, ta_service, gpt_service)
        
        return result
    
    except Exception as e:
        logger.error(f"Error evaluating signal {signal_id}: {e}", exc_info=True)
        return {"error": str(e)}
    
    finally:
        db.close()
