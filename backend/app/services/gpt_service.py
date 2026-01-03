"""
GPT-4o Service

Integrates with OpenAI GPT-4o API for signal evaluation and decision making.
Implements confidence scoring and approval logic.
"""
import logging
import json
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import openai
from sqlalchemy.orm import Session

from app.models.trading import Signal, Trader
from app.core.config import settings

logger = logging.getLogger(__name__)


class GPTService:
    """GPT-4o service for AI-powered signal evaluation."""
    
    # Default configuration
    DEFAULT_MODEL = "gpt-4o"
    DEFAULT_TEMPERATURE = 0.3  # Lower temperature for more consistent decisions
    DEFAULT_MAX_TOKENS = 1000
    DEFAULT_MIN_CONFIDENCE = 0.85
    
    def __init__(self, db: Session):
        """
        Initialize GPT service.
        
        Args:
            db: Database session
        """
        self.db = db
        
        # Configure OpenAI API
        openai.api_key = settings.openai_api_key
        
        if not openai.api_key:
            logger.warning("OpenAI API key not configured")
    
    def evaluate_signal(
        self,
        signal: Signal,
        trader: Trader,
        ta_results: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, float, Dict[str, Any]]:
        """
        Evaluate signal using GPT-4o.
        
        Args:
            signal: Signal instance to evaluate
            trader: Trader who generated the signal
            ta_results: TA prefilter results
            config: Optional configuration overrides
        
        Returns:
            Tuple of (approved: bool, confidence: float, details: dict)
        """
        logger.info(f"Evaluating signal {signal.id} with GPT-4o")
        
        # Get configuration
        cfg = self._get_config(config)
        
        try:
            # Build prompt
            prompt = self._build_evaluation_prompt(signal, trader, ta_results)
            
            # Call GPT-4o API
            response = self._call_gpt_api(prompt, cfg)
            
            if not response:
                return False, 0.0, {"error": "GPT API call failed"}
            
            # Parse response
            approved, confidence, reasoning = self._parse_gpt_response(response, cfg)
            
            # Build result
            result = {
                "signal_id": signal.id,
                "model": cfg["model"],
                "confidence": confidence,
                "min_confidence": cfg["min_confidence"],
                "approved": approved,
                "reasoning": reasoning,
                "raw_response": response,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
            logger.info(
                f"Signal {signal.id} GPT evaluation: "
                f"approved={approved}, confidence={confidence:.2f}"
            )
            
            return approved, confidence, result
        
        except Exception as e:
            logger.error(f"Error evaluating signal {signal.id} with GPT: {e}", exc_info=True)
            return False, 0.0, {"error": str(e)}
    
    def _get_config(self, config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Get configuration with defaults."""
        cfg = {
            "model": self.DEFAULT_MODEL,
            "temperature": self.DEFAULT_TEMPERATURE,
            "max_tokens": self.DEFAULT_MAX_TOKENS,
            "min_confidence": self.DEFAULT_MIN_CONFIDENCE,
        }
        
        if config:
            cfg.update(config)
        
        return cfg
    
    def _build_evaluation_prompt(
        self,
        signal: Signal,
        trader: Trader,
        ta_results: Dict[str, Any],
    ) -> str:
        """
        Build evaluation prompt for GPT-4o.
        
        Args:
            signal: Signal instance
            trader: Trader instance
            ta_results: TA prefilter results
        
        Returns:
            Prompt string
        """
        # Extract TA check results
        rsi_check = ta_results.get("checks", {}).get("rsi", {})
        ema_check = ta_results.get("checks", {}).get("ema200", {})
        atr_check = ta_results.get("checks", {}).get("atr", {})
        
        # Calculate risk/reward ratio
        if signal.stop_loss and signal.take_profit_1:
            risk = abs(signal.entry_price - signal.stop_loss)
            reward = abs(signal.take_profit_1 - signal.entry_price)
            rr_ratio = reward / risk if risk > 0 else 0
        else:
            rr_ratio = None
        
        prompt = f"""You are an expert cryptocurrency trading analyst. Evaluate the following trading signal and provide your decision.

**Signal Information:**
- Symbol: {signal.symbol}
- Side: {signal.side.value}
- Entry Price: {signal.entry_price}
- Stop Loss: {signal.stop_loss or 'Not set'}
- Take Profit 1: {signal.take_profit_1 or 'Not set'}
- Take Profit 2: {signal.take_profit_2 or 'Not set'}
- Take Profit 3: {signal.take_profit_3 or 'Not set'}
- Leverage: {signal.leverage}x
- Risk/Reward Ratio: {f'{rr_ratio:.2f}' if rr_ratio else 'N/A'}

**Trader Information:**
- Name: {trader.name}
- ROI: {trader.roi:.2f}%
- PNL: ${trader.pnl:,.2f}
- Win Rate: {trader.win_rate:.2f}%
- Total Trades: {trader.total_trades}

**Technical Analysis Results:**
- RSI: {rsi_check.get('value', 'N/A')} - {rsi_check.get('reason', 'N/A')}
- EMA200: {ema_check.get('reason', 'N/A')} (Distance: {ema_check.get('distance_percent', 'N/A')}%)
- ATR: {atr_check.get('reason', 'N/A')}

**Your Task:**
Analyze this signal and provide:
1. **Decision**: APPROVE or REJECT
2. **Confidence**: A score from 0.0 to 1.0 (where 1.0 is highest confidence)
3. **Reasoning**: Brief explanation (2-3 sentences)

**Evaluation Criteria:**
- Trader's track record (ROI, win rate, PNL)
- Technical analysis alignment (RSI, EMA200, ATR)
- Risk management (stop loss placement, R:R ratio)
- Market conditions and trend alignment
- Overall signal quality and setup

**Response Format (JSON):**
{{
    "decision": "APPROVE" or "REJECT",
    "confidence": 0.0-1.0,
    "reasoning": "Your explanation here"
}}

Provide your response in valid JSON format only."""
        
        return prompt
    
    def _call_gpt_api(
        self,
        prompt: str,
        config: Dict[str, Any],
    ) -> Optional[str]:
        """
        Call GPT-4o API.
        
        Args:
            prompt: Evaluation prompt
            config: Configuration dict
        
        Returns:
            API response text or None
        """
        try:
            response = openai.ChatCompletion.create(
                model=config["model"],
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert cryptocurrency trading analyst. Provide concise, data-driven evaluations in JSON format."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=config["temperature"],
                max_tokens=config["max_tokens"],
                response_format={"type": "json_object"},  # Force JSON response
            )
            
            # Extract response text
            response_text = response.choices[0].message.content
            
            logger.debug(f"GPT API response: {response_text}")
            return response_text
        
        except Exception as e:
            logger.error(f"Error calling GPT API: {e}", exc_info=True)
            return None
    
    def _parse_gpt_response(
        self,
        response_text: str,
        config: Dict[str, Any],
    ) -> Tuple[bool, float, str]:
        """
        Parse GPT response and extract decision.
        
        Args:
            response_text: GPT response text
            config: Configuration dict
        
        Returns:
            Tuple of (approved: bool, confidence: float, reasoning: str)
        """
        try:
            # Parse JSON response
            response_data = json.loads(response_text)
            
            # Extract fields
            decision = response_data.get("decision", "REJECT").upper()
            confidence = float(response_data.get("confidence", 0.0))
            reasoning = response_data.get("reasoning", "No reasoning provided")
            
            # Validate confidence range
            confidence = max(0.0, min(1.0, confidence))
            
            # Determine approval
            # Signal is approved if:
            # 1. GPT decision is APPROVE
            # 2. Confidence >= min_confidence threshold
            approved = (
                decision == "APPROVE" and
                confidence >= config["min_confidence"]
            )
            
            if decision == "APPROVE" and confidence < config["min_confidence"]:
                reasoning += f" (Rejected: confidence {confidence:.2f} < threshold {config['min_confidence']})"
            
            return approved, confidence, reasoning
        
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing GPT response as JSON: {e}")
            return False, 0.0, f"JSON parse error: {str(e)}"
        
        except Exception as e:
            logger.error(f"Error parsing GPT response: {e}", exc_info=True)
            return False, 0.0, f"Parse error: {str(e)}"
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test GPT API connection.
        
        Returns:
            Test result dict
        """
        try:
            response = openai.ChatCompletion.create(
                model=self.DEFAULT_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": "Respond with 'OK' if you can read this."
                    }
                ],
                max_tokens=10,
            )
            
            response_text = response.choices[0].message.content
            
            return {
                "success": True,
                "model": self.DEFAULT_MODEL,
                "response": response_text,
            }
        
        except Exception as e:
            logger.error(f"GPT API connection test failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
            }
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """
        Get GPT API usage statistics (if available).
        
        Returns:
            Usage stats dict
        """
        # Note: OpenAI doesn't provide real-time usage stats via API
        # This would need to be tracked internally
        return {
            "note": "Usage tracking not implemented",
            "suggestion": "Track API calls in database for monitoring",
        }
