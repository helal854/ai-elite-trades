"""
Pydantic schemas for Signal Evaluation API.

Defines request and response models for the signal evaluation endpoint
that integrates TA Prefilter and GPT Service.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class SignalSideEnum(str, Enum):
    """Signal side enum."""
    LONG = "LONG"
    SHORT = "SHORT"


class EvaluationStageEnum(str, Enum):
    """Evaluation stage enum."""
    TA_PREFILTER = "TA_PREFILTER"
    GPT_DECISION = "GPT_DECISION"
    COMPLETED = "COMPLETED"


class EvaluationResultEnum(str, Enum):
    """Evaluation result enum."""
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ERROR = "ERROR"


# ============================================================================
# Request Models
# ============================================================================

class SignalEvaluationRequest(BaseModel):
    """
    Request model for signal evaluation.
    
    This endpoint evaluates a signal through both TA prefilter and GPT decision stages.
    """
    signal_id: int = Field(..., description="ID of the signal to evaluate", gt=0)
    
    # Optional: Override default configuration
    skip_ta_prefilter: bool = Field(
        default=False,
        description="Skip TA prefilter and go directly to GPT (not recommended)"
    )
    skip_gpt_decision: bool = Field(
        default=False,
        description="Skip GPT decision after TA prefilter (for testing)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "signal_id": 123,
                "skip_ta_prefilter": False,
                "skip_gpt_decision": False,
            }
        }


class ManualEvaluationRequest(BaseModel):
    """
    Request model for manual signal evaluation (without database signal).
    
    Useful for testing the evaluation pipeline with custom signal data.
    """
    # Signal information
    symbol: str = Field(..., description="Trading pair symbol", example="BTCUSDT")
    side: SignalSideEnum = Field(..., description="Signal side (LONG or SHORT)")
    entry_price: float = Field(..., description="Entry price", gt=0)
    stop_loss: float = Field(..., description="Stop-loss price", gt=0)
    take_profit_1: float = Field(..., description="First take-profit target", gt=0)
    leverage: int = Field(..., description="Leverage", ge=1, le=125)
    
    # Trader information (optional)
    trader_nickname: Optional[str] = Field(None, description="Trader nickname")
    trader_roi: Optional[float] = Field(None, description="Trader ROI %")
    trader_pnl: Optional[float] = Field(None, description="Trader PnL")
    trader_win_rate: Optional[float] = Field(None, description="Trader win rate %")
    
    # Configuration overrides
    skip_ta_prefilter: bool = Field(default=False)
    skip_gpt_decision: bool = Field(default=False)
    
    @validator('stop_loss')
    def validate_stop_loss(cls, v, values):
        """Validate stop-loss is on correct side of entry."""
        if 'entry_price' in values and 'side' in values:
            entry = values['entry_price']
            side = values['side']
            
            if side == SignalSideEnum.LONG and v >= entry:
                raise ValueError("LONG signal: stop_loss must be < entry_price")
            if side == SignalSideEnum.SHORT and v <= entry:
                raise ValueError("SHORT signal: stop_loss must be > entry_price")
        
        return v
    
    @validator('take_profit_1')
    def validate_take_profit(cls, v, values):
        """Validate take-profit is on correct side of entry."""
        if 'entry_price' in values and 'side' in values:
            entry = values['entry_price']
            side = values['side']
            
            if side == SignalSideEnum.LONG and v <= entry:
                raise ValueError("LONG signal: take_profit_1 must be > entry_price")
            if side == SignalSideEnum.SHORT and v >= entry:
                raise ValueError("SHORT signal: take_profit_1 must be < entry_price")
        
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "BTCUSDT",
                "side": "LONG",
                "entry_price": 45000.00,
                "stop_loss": 44000.00,
                "take_profit_1": 47000.00,
                "leverage": 10,
                "trader_nickname": "CryptoKing",
                "trader_roi": 125.5,
                "trader_pnl": 50000.00,
                "trader_win_rate": 68.5,
            }
        }


# ============================================================================
# Response Models
# ============================================================================

class TACheckResult(BaseModel):
    """Result of a single TA check."""
    passed: bool = Field(..., description="Whether the check passed")
    value: Optional[float] = Field(None, description="Calculated indicator value")
    threshold: Optional[float] = Field(None, description="Threshold value")
    reason: Optional[str] = Field(None, description="Failure reason if not passed")


class TAPrefilterResult(BaseModel):
    """Result of TA prefilter stage."""
    passed: bool = Field(..., description="Whether all TA checks passed")
    checks: Dict[str, TACheckResult] = Field(..., description="Individual check results")
    summary: str = Field(..., description="Human-readable summary")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")


class GPTDecisionResult(BaseModel):
    """Result of GPT decision stage."""
    approved: bool = Field(..., description="Whether GPT approved the signal")
    confidence: float = Field(..., description="GPT confidence score (0.0-1.0)")
    decision: str = Field(..., description="Decision (APPROVE/REJECT)")
    reasoning: str = Field(..., description="GPT reasoning for the decision")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")


class SignalEvaluationResponse(BaseModel):
    """
    Response model for signal evaluation.
    
    Contains results from both TA prefilter and GPT decision stages.
    """
    # Overall result
    result: EvaluationResultEnum = Field(..., description="Final evaluation result")
    approved: bool = Field(..., description="Whether signal is approved for publishing")
    
    # Signal information
    signal_id: Optional[int] = Field(None, description="Signal ID (if from database)")
    symbol: str = Field(..., description="Trading pair symbol")
    side: str = Field(..., description="Signal side (LONG/SHORT)")
    entry_price: float = Field(..., description="Entry price")
    
    # Evaluation stages
    ta_prefilter: Optional[TAPrefilterResult] = Field(None, description="TA prefilter results")
    gpt_decision: Optional[GPTDecisionResult] = Field(None, description="GPT decision results")
    
    # Stage tracking
    current_stage: EvaluationStageEnum = Field(..., description="Current evaluation stage")
    completed_stages: list[EvaluationStageEnum] = Field(..., description="Completed stages")
    
    # Metadata
    evaluated_at: datetime = Field(..., description="Evaluation timestamp")
    total_execution_time_ms: float = Field(..., description="Total execution time")
    
    # Error information (if any)
    error: Optional[str] = Field(None, description="Error message if evaluation failed")
    error_stage: Optional[EvaluationStageEnum] = Field(None, description="Stage where error occurred")
    
    class Config:
        json_schema_extra = {
            "example": {
                "result": "APPROVED",
                "approved": True,
                "signal_id": 123,
                "symbol": "BTCUSDT",
                "side": "LONG",
                "entry_price": 45000.00,
                "ta_prefilter": {
                    "passed": True,
                    "checks": {
                        "rsi": {
                            "passed": True,
                            "value": 55.2,
                            "threshold": 70.0,
                            "reason": None
                        },
                        "ema200": {
                            "passed": True,
                            "value": 43500.00,
                            "threshold": None,
                            "reason": None
                        },
                        "atr": {
                            "passed": True,
                            "value": 500.00,
                            "threshold": 750.00,
                            "reason": None
                        }
                    },
                    "summary": "All TA checks passed",
                    "execution_time_ms": 250.5
                },
                "gpt_decision": {
                    "approved": True,
                    "confidence": 0.92,
                    "decision": "APPROVE",
                    "reasoning": "Strong uptrend with healthy RSI...",
                    "execution_time_ms": 1500.2
                },
                "current_stage": "COMPLETED",
                "completed_stages": ["TA_PREFILTER", "GPT_DECISION", "COMPLETED"],
                "evaluated_at": "2024-01-04T12:00:00Z",
                "total_execution_time_ms": 1750.7,
                "error": None,
                "error_stage": None
            }
        }


class BatchEvaluationRequest(BaseModel):
    """Request model for batch signal evaluation."""
    signal_ids: list[int] = Field(
        ...,
        description="List of signal IDs to evaluate",
        min_length=1,
        max_length=100
    )
    skip_ta_prefilter: bool = Field(default=False)
    skip_gpt_decision: bool = Field(default=False)
    
    class Config:
        json_schema_extra = {
            "example": {
                "signal_ids": [123, 124, 125],
                "skip_ta_prefilter": False,
                "skip_gpt_decision": False,
            }
        }


class BatchEvaluationResponse(BaseModel):
    """Response model for batch signal evaluation."""
    total: int = Field(..., description="Total signals evaluated")
    approved: int = Field(..., description="Number of approved signals")
    rejected: int = Field(..., description="Number of rejected signals")
    errors: int = Field(..., description="Number of errors")
    
    results: list[SignalEvaluationResponse] = Field(..., description="Individual results")
    
    total_execution_time_ms: float = Field(..., description="Total execution time")
    average_execution_time_ms: float = Field(..., description="Average time per signal")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total": 3,
                "approved": 2,
                "rejected": 1,
                "errors": 0,
                "results": [],  # Would contain SignalEvaluationResponse objects
                "total_execution_time_ms": 5000.0,
                "average_execution_time_ms": 1666.7
            }
        }
