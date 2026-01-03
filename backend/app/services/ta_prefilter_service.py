"""
Technical Analysis Prefilter Service

Performs technical analysis checks on signals before GPT-4o evaluation.
Implements RSI, EMA200, and ATR volatility filters.
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from sqlalchemy.orm import Session

from app.models.trading import Signal, SignalSide, MarketSnapshot
from app.services.binance_service import BinanceService

logger = logging.getLogger(__name__)


class TAPrefilterService:
    """Technical Analysis prefilter for signal validation."""
    
    # Default TA thresholds
    DEFAULT_RSI_OVERSOLD = 30.0
    DEFAULT_RSI_OVERBOUGHT = 70.0
    DEFAULT_ATR_MULTIPLIER = 1.5
    DEFAULT_EMA_PERIOD = 200
    DEFAULT_LOOKBACK_CANDLES = 300  # For EMA200 calculation
    
    def __init__(self, db: Session):
        """
        Initialize TA prefilter service.
        
        Args:
            db: Database session
        """
        self.db = db
        self.binance = BinanceService()
    
    def evaluate_signal(
        self,
        signal: Signal,
        config: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Evaluate signal using TA prefilter.
        
        Args:
            signal: Signal instance to evaluate
            config: Optional configuration overrides
        
        Returns:
            Tuple of (passed: bool, details: dict)
        """
        logger.info(f"Evaluating signal {signal.id} with TA prefilter")
        
        # Get configuration
        cfg = self._get_config(config)
        
        # Initialize result
        result = {
            "signal_id": signal.id,
            "symbol": signal.symbol,
            "side": signal.side.value,
            "checks": {},
            "passed": False,
            "reason": None,
        }
        
        try:
            # Fetch market data
            market_data = self._fetch_market_data(signal.symbol, cfg)
            if not market_data:
                result["reason"] = "Failed to fetch market data"
                return False, result
            
            # Perform TA checks
            rsi_passed, rsi_details = self._check_rsi(signal, market_data, cfg)
            ema_passed, ema_details = self._check_ema200(signal, market_data, cfg)
            atr_passed, atr_details = self._check_atr_volatility(signal, market_data, cfg)
            
            # Store check results
            result["checks"]["rsi"] = rsi_details
            result["checks"]["ema200"] = ema_details
            result["checks"]["atr"] = atr_details
            
            # Determine overall result
            all_passed = rsi_passed and ema_passed and atr_passed
            result["passed"] = all_passed
            
            if not all_passed:
                failed_checks = []
                if not rsi_passed:
                    failed_checks.append("RSI")
                if not ema_passed:
                    failed_checks.append("EMA200")
                if not atr_passed:
                    failed_checks.append("ATR")
                result["reason"] = f"Failed checks: {', '.join(failed_checks)}"
            
            logger.info(f"Signal {signal.id} TA evaluation: {result['passed']}")
            return all_passed, result
        
        except Exception as e:
            logger.error(f"Error evaluating signal {signal.id}: {e}", exc_info=True)
            result["reason"] = f"Evaluation error: {str(e)}"
            return False, result
    
    def _get_config(self, config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Get configuration with defaults."""
        cfg = {
            "rsi_oversold": self.DEFAULT_RSI_OVERSOLD,
            "rsi_overbought": self.DEFAULT_RSI_OVERBOUGHT,
            "atr_multiplier": self.DEFAULT_ATR_MULTIPLIER,
            "ema_period": self.DEFAULT_EMA_PERIOD,
            "lookback_candles": self.DEFAULT_LOOKBACK_CANDLES,
        }
        
        if config:
            cfg.update(config)
        
        return cfg
    
    def _fetch_market_data(
        self,
        symbol: str,
        config: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch market data for TA analysis.
        
        Args:
            symbol: Trading symbol
            config: Configuration dict
        
        Returns:
            Market data dict or None
        """
        try:
            # Fetch OHLCV data (15m candles for better accuracy)
            klines = self.binance.get_klines(
                symbol=symbol,
                interval="15m",
                limit=config["lookback_candles"],
            )
            
            if not klines or len(klines) < config["ema_period"]:
                logger.warning(f"Insufficient klines for {symbol}: {len(klines) if klines else 0}")
                return None
            
            # Convert to numpy arrays
            closes = np.array([float(k[4]) for k in klines])  # Close prices
            highs = np.array([float(k[2]) for k in klines])   # High prices
            lows = np.array([float(k[3]) for k in klines])    # Low prices
            
            return {
                "symbol": symbol,
                "closes": closes,
                "highs": highs,
                "lows": lows,
                "current_price": closes[-1],
                "timestamp": datetime.utcnow(),
            }
        
        except Exception as e:
            logger.error(f"Error fetching market data for {symbol}: {e}", exc_info=True)
            return None
    
    def _check_rsi(
        self,
        signal: Signal,
        market_data: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Check RSI (Relative Strength Index).
        
        RSI Rules:
        - LONG signals: RSI should NOT be > overbought (70)
        - SHORT signals: RSI should NOT be < oversold (30)
        
        Args:
            signal: Signal instance
            market_data: Market data dict
            config: Configuration dict
        
        Returns:
            Tuple of (passed: bool, details: dict)
        """
        try:
            # Calculate RSI (14 period)
            rsi = self._calculate_rsi(market_data["closes"], period=14)
            
            # Determine pass/fail based on side
            if signal.side == SignalSide.LONG:
                # LONG: Avoid overbought conditions
                passed = rsi <= config["rsi_overbought"]
                reason = "RSI not overbought" if passed else f"RSI overbought ({rsi:.2f} > {config['rsi_overbought']})"
            else:  # SHORT
                # SHORT: Avoid oversold conditions
                passed = rsi >= config["rsi_oversold"]
                reason = "RSI not oversold" if passed else f"RSI oversold ({rsi:.2f} < {config['rsi_oversold']})"
            
            details = {
                "indicator": "RSI",
                "value": round(rsi, 2),
                "threshold_oversold": config["rsi_oversold"],
                "threshold_overbought": config["rsi_overbought"],
                "passed": passed,
                "reason": reason,
            }
            
            logger.debug(f"RSI check for {signal.symbol}: {rsi:.2f} - {reason}")
            return passed, details
        
        except Exception as e:
            logger.error(f"Error calculating RSI: {e}", exc_info=True)
            return False, {
                "indicator": "RSI",
                "error": str(e),
                "passed": False,
                "reason": "RSI calculation failed",
            }
    
    def _check_ema200(
        self,
        signal: Signal,
        market_data: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Check EMA200 (Exponential Moving Average 200).
        
        EMA200 Rules:
        - LONG signals: Price should be ABOVE EMA200 (uptrend)
        - SHORT signals: Price should be BELOW EMA200 (downtrend)
        
        Args:
            signal: Signal instance
            market_data: Market data dict
            config: Configuration dict
        
        Returns:
            Tuple of (passed: bool, details: dict)
        """
        try:
            # Calculate EMA200
            ema200 = self._calculate_ema(
                market_data["closes"],
                period=config["ema_period"],
            )
            
            current_price = market_data["current_price"]
            
            # Determine pass/fail based on side
            if signal.side == SignalSide.LONG:
                # LONG: Price should be above EMA200
                passed = current_price > ema200
                reason = "Price above EMA200 (uptrend)" if passed else f"Price below EMA200 (downtrend)"
            else:  # SHORT
                # SHORT: Price should be below EMA200
                passed = current_price < ema200
                reason = "Price below EMA200 (downtrend)" if passed else f"Price above EMA200 (uptrend)"
            
            details = {
                "indicator": "EMA200",
                "ema_value": round(ema200, 8),
                "current_price": round(current_price, 8),
                "distance_percent": round(((current_price - ema200) / ema200) * 100, 2),
                "passed": passed,
                "reason": reason,
            }
            
            logger.debug(f"EMA200 check for {signal.symbol}: Price={current_price:.8f}, EMA200={ema200:.8f} - {reason}")
            return passed, details
        
        except Exception as e:
            logger.error(f"Error calculating EMA200: {e}", exc_info=True)
            return False, {
                "indicator": "EMA200",
                "error": str(e),
                "passed": False,
                "reason": "EMA200 calculation failed",
            }
    
    def _check_atr_volatility(
        self,
        signal: Signal,
        market_data: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Check ATR (Average True Range) volatility.
        
        ATR Rules:
        - Stop loss should be reasonable relative to ATR
        - SL distance should be > ATR * multiplier (default 1.5)
        - This prevents too-tight stop losses in volatile markets
        
        Args:
            signal: Signal instance
            market_data: Market data dict
            config: Configuration dict
        
        Returns:
            Tuple of (passed: bool, details: dict)
        """
        try:
            # Calculate ATR (14 period)
            atr = self._calculate_atr(
                market_data["highs"],
                market_data["lows"],
                market_data["closes"],
                period=14,
            )
            
            # Check if signal has stop loss
            if not signal.stop_loss:
                # No SL defined, pass by default
                return True, {
                    "indicator": "ATR",
                    "atr_value": round(atr, 8),
                    "passed": True,
                    "reason": "No stop loss defined",
                }
            
            # Calculate SL distance
            entry_price = signal.entry_price
            sl_distance = abs(entry_price - signal.stop_loss)
            sl_distance_percent = (sl_distance / entry_price) * 100
            
            # Calculate minimum SL distance based on ATR
            min_sl_distance = atr * config["atr_multiplier"]
            min_sl_distance_percent = (min_sl_distance / entry_price) * 100
            
            # Check if SL distance is reasonable
            passed = sl_distance >= min_sl_distance
            
            if passed:
                reason = f"SL distance ({sl_distance_percent:.2f}%) > ATR threshold ({min_sl_distance_percent:.2f}%)"
            else:
                reason = f"SL too tight: {sl_distance_percent:.2f}% < {min_sl_distance_percent:.2f}% (ATR threshold)"
            
            details = {
                "indicator": "ATR",
                "atr_value": round(atr, 8),
                "atr_multiplier": config["atr_multiplier"],
                "sl_distance": round(sl_distance, 8),
                "sl_distance_percent": round(sl_distance_percent, 2),
                "min_sl_distance": round(min_sl_distance, 8),
                "min_sl_distance_percent": round(min_sl_distance_percent, 2),
                "passed": passed,
                "reason": reason,
            }
            
            logger.debug(f"ATR check for {signal.symbol}: ATR={atr:.8f}, SL distance={sl_distance_percent:.2f}% - {reason}")
            return passed, details
        
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}", exc_info=True)
            return False, {
                "indicator": "ATR",
                "error": str(e),
                "passed": False,
                "reason": "ATR calculation failed",
            }
    
    # Technical Indicator Calculations
    
    def _calculate_rsi(self, closes: np.ndarray, period: int = 14) -> float:
        """
        Calculate RSI (Relative Strength Index).
        
        Args:
            closes: Array of close prices
            period: RSI period (default: 14)
        
        Returns:
            RSI value (0-100)
        """
        # Calculate price changes
        deltas = np.diff(closes)
        
        # Separate gains and losses
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        # Calculate average gains and losses
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        # Avoid division by zero
        if avg_loss == 0:
            return 100.0
        
        # Calculate RS and RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def _calculate_ema(self, closes: np.ndarray, period: int) -> float:
        """
        Calculate EMA (Exponential Moving Average).
        
        Args:
            closes: Array of close prices
            period: EMA period
        
        Returns:
            Current EMA value
        """
        # Calculate multiplier
        multiplier = 2 / (period + 1)
        
        # Initialize EMA with SMA
        sma = np.mean(closes[:period])
        ema = sma
        
        # Calculate EMA for remaining periods
        for price in closes[period:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        
        return ema
    
    def _calculate_atr(
        self,
        highs: np.ndarray,
        lows: np.ndarray,
        closes: np.ndarray,
        period: int = 14,
    ) -> float:
        """
        Calculate ATR (Average True Range).
        
        Args:
            highs: Array of high prices
            lows: Array of low prices
            closes: Array of close prices
            period: ATR period (default: 14)
        
        Returns:
            Current ATR value
        """
        # Calculate True Range
        tr_list = []
        for i in range(1, len(closes)):
            high_low = highs[i] - lows[i]
            high_close = abs(highs[i] - closes[i - 1])
            low_close = abs(lows[i] - closes[i - 1])
            tr = max(high_low, high_close, low_close)
            tr_list.append(tr)
        
        tr_array = np.array(tr_list)
        
        # Calculate ATR as simple moving average of TR
        atr = np.mean(tr_array[-period:])
        
        return atr
    
    def get_ta_summary(
        self,
        symbol: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Get TA summary for a symbol (for debugging/monitoring).
        
        Args:
            symbol: Trading symbol
            config: Optional configuration overrides
        
        Returns:
            TA summary dict
        """
        cfg = self._get_config(config)
        market_data = self._fetch_market_data(symbol, cfg)
        
        if not market_data:
            return {"error": "Failed to fetch market data"}
        
        try:
            rsi = self._calculate_rsi(market_data["closes"], period=14)
            ema200 = self._calculate_ema(market_data["closes"], period=cfg["ema_period"])
            atr = self._calculate_atr(
                market_data["highs"],
                market_data["lows"],
                market_data["closes"],
                period=14,
            )
            
            return {
                "symbol": symbol,
                "timestamp": market_data["timestamp"].isoformat(),
                "current_price": round(market_data["current_price"], 8),
                "rsi": round(rsi, 2),
                "ema200": round(ema200, 8),
                "atr": round(atr, 8),
                "price_vs_ema200": "above" if market_data["current_price"] > ema200 else "below",
                "distance_from_ema200_percent": round(
                    ((market_data["current_price"] - ema200) / ema200) * 100, 2
                ),
            }
        
        except Exception as e:
            logger.error(f"Error generating TA summary: {e}", exc_info=True)
            return {"error": str(e)}
