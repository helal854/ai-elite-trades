"""
Signal Evaluation API Router.

Provides endpoints for evaluating trading signals through TA prefilter and GPT decision stages.
"""
import logging
import time
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_admin
from app.models.security import Admin
from app.models.trading import Signal, Trader, SignalStatus
from app.services.ta_prefilter_service import TAPrefilterService
from app.services.gpt_service import GPTService
from app.api.schemas.signal_evaluation import (
    SignalEvaluationRequest,
    SignalEvaluationResponse,
    ManualEvaluationRequest,
    BatchEvaluationRequest,
    BatchEvaluationResponse,
    EvaluationResultEnum,
    EvaluationStageEnum,
    TAPrefilterResult,
    GPTDecisionResult,
    TACheckResult,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/signals/evaluate", tags=["Signal Evaluation"])


# ============================================================================
# Helper Functions
# ============================================================================

def _build_ta_prefilter_result(passed: bool, details: dict, execution_time_ms: float) -> TAPrefilterResult:
    """Build TAPrefilterResult from service response."""
    checks = {}
    
    for check_name, check_data in details.get("checks", {}).items():
        checks[check_name] = TACheckResult(
            passed=check_data.get("passed", False),
            value=check_data.get("value"),
            threshold=check_data.get("threshold"),
            reason=check_data.get("reason"),
        )
    
    return TAPrefilterResult(
        passed=passed,
        checks=checks,
        summary=details.get("summary", "TA prefilter completed"),
        execution_time_ms=execution_time_ms,
    )


def _build_gpt_decision_result(
    approved: bool,
    confidence: float,
    details: dict,
    execution_time_ms: float
) -> GPTDecisionResult:
    """Build GPTDecisionResult from service response."""
    return GPTDecisionResult(
        approved=approved,
        confidence=confidence,
        decision=details.get("decision", "REJECT"),
        reasoning=details.get("reasoning", "No reasoning provided"),
        execution_time_ms=execution_time_ms,
    )


async def _evaluate_signal_internal(
    signal: Signal,
    trader: Trader,
    db: Session,
    skip_ta: bool = False,
    skip_gpt: bool = False,
) -> SignalEvaluationResponse:
    """
    Internal signal evaluation logic.
    
    Args:
        signal: Signal to evaluate
        trader: Trader who created the signal
        db: Database session
        skip_ta: Skip TA prefilter
        skip_gpt: Skip GPT decision
    
    Returns:
        SignalEvaluationResponse with evaluation results
    """
    start_time = time.time()
    completed_stages = []
    current_stage = EvaluationStageEnum.TA_PREFILTER
    
    ta_result = None
    gpt_result = None
    final_approved = False
    final_result = EvaluationResultEnum.REJECTED
    error_message = None
    error_stage = None
    
    try:
        # Stage 1: TA Prefilter
        if not skip_ta:
            logger.info(f"Starting TA prefilter for signal {signal.id}")
            ta_start = time.time()
            
            ta_service = TAPrefilterService(db)
            ta_passed, ta_details = ta_service.evaluate_signal(signal)
            
            ta_execution_time = (time.time() - ta_start) * 1000
            ta_result = _build_ta_prefilter_result(ta_passed, ta_details, ta_execution_time)
            completed_stages.append(EvaluationStageEnum.TA_PREFILTER)
            
            logger.info(f"TA prefilter result for signal {signal.id}: {ta_passed}")
            
            if not ta_passed:
                # TA prefilter failed, reject signal
                final_result = EvaluationResultEnum.REJECTED
                final_approved = False
                current_stage = EvaluationStageEnum.COMPLETED
                completed_stages.append(EvaluationStageEnum.COMPLETED)
                
                total_time = (time.time() - start_time) * 1000
                
                return SignalEvaluationResponse(
                    result=final_result,
                    approved=final_approved,
                    signal_id=signal.id,
                    symbol=signal.symbol,
                    side=signal.side.value,
                    entry_price=float(signal.entry_price),
                    ta_prefilter=ta_result,
                    gpt_decision=None,
                    current_stage=current_stage,
                    completed_stages=completed_stages,
                    evaluated_at=datetime.utcnow(),
                    total_execution_time_ms=total_time,
                    error=None,
                    error_stage=None,
                )
        else:
            logger.info(f"Skipping TA prefilter for signal {signal.id}")
        
        # Stage 2: GPT Decision
        if not skip_gpt:
            current_stage = EvaluationStageEnum.GPT_DECISION
            logger.info(f"Starting GPT decision for signal {signal.id}")
            gpt_start = time.time()
            
            gpt_service = GPTService(db)
            
            # Prepare TA results for GPT (if available)
            ta_results_for_gpt = ta_result.model_dump() if ta_result else None
            
            gpt_approved, gpt_confidence, gpt_details = gpt_service.evaluate_signal(
                signal=signal,
                trader=trader,
                ta_results=ta_results_for_gpt,
            )
            
            gpt_execution_time = (time.time() - gpt_start) * 1000
            gpt_result = _build_gpt_decision_result(
                gpt_approved,
                gpt_confidence,
                gpt_details,
                gpt_execution_time
            )
            completed_stages.append(EvaluationStageEnum.GPT_DECISION)
            
            logger.info(f"GPT decision for signal {signal.id}: {gpt_approved} (confidence: {gpt_confidence})")
            
            final_approved = gpt_approved
            final_result = EvaluationResultEnum.APPROVED if gpt_approved else EvaluationResultEnum.REJECTED
        else:
            logger.info(f"Skipping GPT decision for signal {signal.id}")
            # If TA passed and GPT skipped, approve by default
            final_approved = ta_result.passed if ta_result else True
            final_result = EvaluationResultEnum.APPROVED if final_approved else EvaluationResultEnum.REJECTED
        
        # Evaluation completed
        current_stage = EvaluationStageEnum.COMPLETED
        completed_stages.append(EvaluationStageEnum.COMPLETED)
        
    except Exception as e:
        logger.error(f"Error evaluating signal {signal.id}: {str(e)}", exc_info=True)
        error_message = str(e)
        error_stage = current_stage
        final_result = EvaluationResultEnum.ERROR
        final_approved = False
    
    total_time = (time.time() - start_time) * 1000
    
    return SignalEvaluationResponse(
        result=final_result,
        approved=final_approved,
        signal_id=signal.id,
        symbol=signal.symbol,
        side=signal.side.value,
        entry_price=float(signal.entry_price),
        ta_prefilter=ta_result,
        gpt_decision=gpt_result,
        current_stage=current_stage,
        completed_stages=completed_stages,
        evaluated_at=datetime.utcnow(),
        total_execution_time_ms=total_time,
        error=error_message,
        error_stage=error_stage,
    )


# ============================================================================
# API Endpoints
# ============================================================================

@router.post(
    "",
    response_model=SignalEvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate a signal",
    description="Evaluate a signal through TA prefilter and GPT decision stages",
)
async def evaluate_signal(
    request: SignalEvaluationRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    """
    Evaluate a trading signal through the complete evaluation pipeline.
    
    **Evaluation Pipeline:**
    1. **TA Prefilter**: RSI, EMA200, ATR checks
    2. **GPT Decision**: GPT-4o evaluation with confidence threshold
    
    **Returns:**
    - Complete evaluation results with stage-by-stage breakdown
    - Final approval decision (APPROVED/REJECTED/ERROR)
    - Execution time for each stage
    """
    logger.info(f"Admin {current_admin.email} evaluating signal {request.signal_id}")
    
    # Fetch signal from database
    signal = db.query(Signal).filter(Signal.id == request.signal_id).first()
    if not signal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Signal {request.signal_id} not found"
        )
    
    # Fetch trader
    trader = db.query(Trader).filter(Trader.id == signal.trader_id).first()
    if not trader:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trader {signal.trader_id} not found"
        )
    
    # Evaluate signal
    result = await _evaluate_signal_internal(
        signal=signal,
        trader=trader,
        db=db,
        skip_ta=request.skip_ta_prefilter,
        skip_gpt=request.skip_gpt_decision,
    )
    
    logger.info(f"Signal {request.signal_id} evaluation completed: {result.result}")
    
    return result


@router.post(
    "/manual",
    response_model=SignalEvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate a manual signal",
    description="Evaluate a signal without requiring it to exist in the database (for testing)",
)
async def evaluate_manual_signal(
    request: ManualEvaluationRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    """
    Evaluate a manually provided signal (without database record).
    
    **Use Cases:**
    - Testing the evaluation pipeline
    - Evaluating hypothetical signals
    - Quick signal validation
    
    **Note:** This endpoint does not create a database record.
    """
    logger.info(f"Admin {current_admin.email} evaluating manual signal {request.symbol} {request.side}")
    
    # Create temporary Signal object (not persisted)
    from app.models.trading import SignalSide
    
    temp_signal = Signal(
        symbol=request.symbol,
        side=SignalSide[request.side.value],
        entry_price=request.entry_price,
        stop_loss=request.stop_loss,
        take_profit_1=request.take_profit_1,
        leverage=request.leverage,
        status=SignalStatus.PENDING_APPROVAL,
    )
    
    # Create temporary Trader object (if provided)
    temp_trader = Trader(
        nickname=request.trader_nickname or "Manual",
        roi=request.trader_roi or 0.0,
        pnl=request.trader_pnl or 0.0,
        win_rate=request.trader_win_rate or 0.0,
    )
    
    # Evaluate signal
    result = await _evaluate_signal_internal(
        signal=temp_signal,
        trader=temp_trader,
        db=db,
        skip_ta=request.skip_ta_prefilter,
        skip_gpt=request.skip_gpt_decision,
    )
    
    # Remove signal_id from response (since it's not a real signal)
    result.signal_id = None
    
    logger.info(f"Manual signal {request.symbol} {request.side} evaluation completed: {result.result}")
    
    return result


@router.post(
    "/batch",
    response_model=BatchEvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate multiple signals",
    description="Evaluate multiple signals in a single request",
)
async def evaluate_batch_signals(
    request: BatchEvaluationRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    """
    Evaluate multiple signals in batch.
    
    **Limits:**
    - Maximum 100 signals per request
    - Signals are evaluated sequentially
    
    **Returns:**
    - Individual results for each signal
    - Summary statistics (approved/rejected/errors)
    - Total and average execution times
    """
    logger.info(f"Admin {current_admin.email} evaluating batch of {len(request.signal_ids)} signals")
    
    start_time = time.time()
    results: List[SignalEvaluationResponse] = []
    
    approved_count = 0
    rejected_count = 0
    error_count = 0
    
    for signal_id in request.signal_ids:
        try:
            # Fetch signal
            signal = db.query(Signal).filter(Signal.id == signal_id).first()
            if not signal:
                logger.warning(f"Signal {signal_id} not found, skipping")
                error_count += 1
                continue
            
            # Fetch trader
            trader = db.query(Trader).filter(Trader.id == signal.trader_id).first()
            if not trader:
                logger.warning(f"Trader {signal.trader_id} not found for signal {signal_id}, skipping")
                error_count += 1
                continue
            
            # Evaluate signal
            result = await _evaluate_signal_internal(
                signal=signal,
                trader=trader,
                db=db,
                skip_ta=request.skip_ta_prefilter,
                skip_gpt=request.skip_gpt_decision,
            )
            
            results.append(result)
            
            if result.result == EvaluationResultEnum.APPROVED:
                approved_count += 1
            elif result.result == EvaluationResultEnum.REJECTED:
                rejected_count += 1
            else:
                error_count += 1
        
        except Exception as e:
            logger.error(f"Error evaluating signal {signal_id}: {str(e)}", exc_info=True)
            error_count += 1
    
    total_time = (time.time() - start_time) * 1000
    average_time = total_time / len(results) if results else 0
    
    logger.info(
        f"Batch evaluation completed: {approved_count} approved, "
        f"{rejected_count} rejected, {error_count} errors"
    )
    
    return BatchEvaluationResponse(
        total=len(results),
        approved=approved_count,
        rejected=rejected_count,
        errors=error_count,
        results=results,
        total_execution_time_ms=total_time,
        average_execution_time_ms=average_time,
    )


@router.get(
    "/config",
    summary="Get evaluation configuration",
    description="Get current TA prefilter and GPT decision configuration",
)
async def get_evaluation_config(
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin),
):
    """
    Get current evaluation configuration.
    
    **Returns:**
    - TA prefilter thresholds (RSI, EMA200, ATR)
    - GPT decision parameters (model, confidence threshold, temperature)
    """
    ta_service = TAPrefilterService(db)
    gpt_service = GPTService(db)
    
    return {
        "ta_prefilter": {
            "rsi_overbought_threshold": ta_service.config.rsi_overbought_threshold,
            "rsi_oversold_threshold": ta_service.config.rsi_oversold_threshold,
            "atr_multiplier": ta_service.config.atr_multiplier,
            "rsi_period": ta_service.config.rsi_period,
            "ema_period": ta_service.config.ema_period,
            "atr_period": ta_service.config.atr_period,
        },
        "gpt_decision": {
            "model": gpt_service.config.model,
            "min_confidence": gpt_service.config.min_confidence,
            "temperature": gpt_service.config.temperature,
            "max_tokens": gpt_service.config.max_tokens,
        },
    }
