"""
Unit tests for TA Prefilter Service.

Tests all three technical indicators (RSI, EMA200, ATR) with mocked Binance API calls.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import numpy as np

from app.services.ta_prefilter_service import TAPrefilterService
from app.models.trading import Signal, SignalSide


class TestTAPrefilterService:
    """Test suite for TA Prefilter Service."""
    
    def test_init(self, db_session):
        """Test service initialization."""
        service = TAPrefilterService(db_session)
        assert service.db == db_session
    
    # RSI Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_rsi_check_long_passed(self, mock_fetch, db_session, sample_long_signal, mock_binance_klines_btc):
        """Test RSI check passes for LONG signal with healthy RSI."""
        # Mock Binance API response
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # RSI should be in healthy range (not overbought)
        assert details['checks']['rsi']['passed'] == True
        assert details['checks']['rsi']['value'] < 70.0
        assert "overbought" not in details['checks']['rsi']['reason'].lower()
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_rsi_check_long_failed_overbought(self, mock_fetch, db_session, sample_long_signal):
        """Test RSI check fails for LONG signal when RSI is overbought."""
        # Create klines with high RSI (overbought)
        klines = self._create_overbought_klines()
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # Should fail due to overbought RSI
        assert details['checks']['rsi']['passed'] == False
        assert details['checks']['rsi']['value'] > 70.0
        assert "overbought" in details['checks']['rsi']['reason'].lower()
        assert passed == False
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_rsi_check_short_passed(self, mock_fetch, db_session, sample_short_signal, mock_binance_klines_eth):
        """Test RSI check passes for SHORT signal with healthy RSI."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_eth)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_short_signal)
        
        # RSI should be in healthy range (not oversold)
        assert details['checks']['rsi']['passed'] == True
        assert details['checks']['rsi']['value'] > 30.0
        assert "oversold" not in details['checks']['rsi']['reason'].lower()
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_rsi_check_short_failed_oversold(self, mock_fetch, db_session, sample_short_signal):
        """Test RSI check fails for SHORT signal when RSI is oversold."""
        # Create klines with low RSI (oversold)
        klines = self._create_oversold_klines()
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_short_signal)
        
        # Should fail due to oversold RSI
        assert details['checks']['rsi']['passed'] == False
        assert details['checks']['rsi']['value'] < 30.0
        assert "oversold" in details['checks']['rsi']['reason'].lower()
        assert passed == False
    
    # EMA200 Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_ema200_check_long_passed(self, mock_fetch, db_session, sample_long_signal, mock_binance_klines_btc):
        """Test EMA200 check passes for LONG signal when price is above EMA200."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # Price should be above EMA200 (uptrend)
        assert details['checks']['ema200']['passed'] == True
        assert details['checks']['ema200']['current_price'] > details['checks']['ema200']['ema_value']
        assert "above" in details['checks']['ema200']['reason'].lower()
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_ema200_check_long_failed(self, mock_fetch, db_session, sample_long_signal):
        """Test EMA200 check fails for LONG signal when price is below EMA200."""
        # Create klines with downtrend (price below EMA200)
        klines = self._create_downtrend_klines()
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # Should fail due to price below EMA200
        assert details['checks']['ema200']['passed'] == False
        assert details['checks']['ema200']['current_price'] < details['checks']['ema200']['ema_value']
        assert "below" in details['checks']['ema200']['reason'].lower()
        assert passed == False
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_ema200_check_short_passed(self, mock_fetch, db_session, sample_short_signal):
        """Test EMA200 check passes for SHORT signal when price is below EMA200."""
        # Create klines with downtrend
        klines = self._create_downtrend_klines(base_price=2800.0)
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_short_signal)
        
        # Price should be below EMA200 (downtrend)
        assert details['checks']['ema200']['passed'] == True
        assert details['checks']['ema200']['current_price'] < details['checks']['ema200']['ema_value']
        assert "below" in details['checks']['ema200']['reason'].lower()
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_ema200_check_short_failed(self, mock_fetch, db_session, sample_short_signal, mock_binance_klines_btc):
        """Test EMA200 check fails for SHORT signal when price is above EMA200."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_short_signal)
        
        # Should fail due to price above EMA200 (uptrend, not suitable for SHORT)
        assert details['checks']['ema200']['passed'] == False
        assert details['checks']['ema200']['current_price'] > details['checks']['ema200']['ema_value']
        assert "above" in details['checks']['ema200']['reason'].lower()
        assert passed == False
    
    # ATR Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_atr_check_passed(self, mock_fetch, db_session, sample_long_signal, mock_binance_klines_btc):
        """Test ATR check passes when stop loss distance is sufficient."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # SL distance should be > ATR * 1.5
        assert details['checks']['atr']['passed'] == True
        assert details['checks']['atr']['sl_distance_percent'] > details['checks']['atr']['min_sl_distance_percent']
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_atr_check_failed_tight_sl(self, mock_fetch, db_session, sample_long_signal):
        """Test ATR check fails when stop loss is too tight."""
        # Create signal with very tight stop loss
        sample_long_signal.stop_loss = 44950.00  # Only $50 away from entry
        
        # Create klines with high volatility (high ATR)
        klines = self._create_high_volatility_klines()
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # Should fail due to tight SL relative to ATR
        assert details['checks']['atr']['passed'] == False
        assert details['checks']['atr']['sl_distance_percent'] < details['checks']['atr']['min_sl_distance_percent']
        assert "too tight" in details['checks']['atr']['reason'].lower() or "less than" in details['checks']['atr']['reason'].lower()
        assert passed == False
    
    # Integration Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_evaluate_signal_all_checks_passed(self, mock_fetch, db_session, sample_long_signal, mock_binance_klines_btc):
        """Test complete signal evaluation when all checks pass."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # All checks should pass
        assert passed == True
        assert details['passed'] == True
        assert details['checks']['rsi']['passed'] == True
        assert details['checks']['ema200']['passed'] == True
        assert details['checks']['atr']['passed'] == True
        assert details['reason'] is None
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_evaluate_signal_fails_early(self, mock_fetch, db_session, sample_long_signal):
        """Test that evaluation fails early when first check fails."""
        # Create klines with overbought RSI
        klines = self._create_overbought_klines()
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal)
        
        # Should fail on RSI check
        assert passed == False
        assert details['passed'] == False
        assert details['checks']['rsi']['passed'] == False
        assert details['reason'] is not None
        assert "rsi" in details['reason'].lower()
    
    # Configuration Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_custom_config(self, mock_fetch, db_session, sample_long_signal, mock_binance_klines_btc):
        """Test evaluation with custom configuration."""
        mock_fetch.return_value = self._parse_klines(mock_binance_klines_btc)
        
        # Custom config with more lenient thresholds
        config = {
            "rsi_overbought": 80.0,  # More lenient
            "rsi_oversold": 20.0,
            "atr_multiplier": 1.0,   # Tighter SL allowed
        }
        
        service = TAPrefilterService(db_session)
        passed, details = service.evaluate_signal(sample_long_signal, config=config)
        
        # Should use custom thresholds
        assert details['checks']['rsi']['threshold_overbought'] == 80.0
        assert details['checks']['atr']['atr_multiplier'] == 1.0
    
    # Error Handling Tests
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_binance_api_error(self, mock_fetch, db_session, sample_long_signal):
        """Test handling of Binance API errors."""
        # Simulate API error
        mock_fetch.side_effect = Exception("Binance API error")
        
        service = TAPrefilterService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(sample_long_signal)
        
        assert "Binance API error" in str(exc_info.value)
    
    @patch('app.services.ta_prefilter_service.TAPrefilterService._fetch_market_data')
    def test_insufficient_data(self, mock_fetch, db_session, sample_long_signal):
        """Test handling of insufficient market data."""
        # Return only 50 candles (need 300 for calculations)
        klines = self._create_uptrend_klines(num_candles=50)
        mock_fetch.return_value = self._parse_klines(klines)
        
        service = TAPrefilterService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(sample_long_signal)
        
        assert "insufficient" in str(exc_info.value).lower() or "not enough" in str(exc_info.value).lower()
    
    # Helper Methods
    
    def _parse_klines(self, klines):
        """Parse Binance klines format into arrays."""
        closes = np.array([float(k[4]) for k in klines])
        highs = np.array([float(k[2]) for k in klines])
        lows = np.array([float(k[3]) for k in klines])
        
        return {
            "closes": closes,
            "highs": highs,
            "lows": lows,
            "current_price": closes[-1],
        }
    
    def _create_uptrend_klines(self, base_price=40000.0, num_candles=300):
        """Create klines with uptrend."""
        trend = np.linspace(0, 5000, num_candles)
        noise = np.random.normal(0, 200, num_candles)
        
        closes = base_price + trend + noise
        highs = closes + np.abs(np.random.normal(100, 50, num_candles))
        lows = closes - np.abs(np.random.normal(100, 50, num_candles))
        opens = np.roll(closes, 1)
        opens[0] = closes[0]
        
        klines = []
        for i in range(num_candles):
            klines.append([
                1640000000000 + (i * 900000),
                str(opens[i]),
                str(highs[i]),
                str(lows[i]),
                str(closes[i]),
                "1000.0",
                1640000900000 + (i * 900000),
                "45000000.0",
                1000,
                "500.0",
                "22500000.0",
                "0"
            ])
        
        return klines
    
    def _create_downtrend_klines(self, base_price=45000.0, num_candles=300):
        """Create klines with downtrend."""
        trend = np.linspace(0, -5000, num_candles)
        noise = np.random.normal(0, 200, num_candles)
        
        closes = base_price + trend + noise
        highs = closes + np.abs(np.random.normal(100, 50, num_candles))
        lows = closes - np.abs(np.random.normal(100, 50, num_candles))
        opens = np.roll(closes, 1)
        opens[0] = closes[0]
        
        klines = []
        for i in range(num_candles):
            klines.append([
                1640000000000 + (i * 900000),
                str(opens[i]),
                str(highs[i]),
                str(lows[i]),
                str(closes[i]),
                "1000.0",
                1640000900000 + (i * 900000),
                "45000000.0",
                1000,
                "500.0",
                "22500000.0",
                "0"
            ])
        
        return klines
    
    def _create_overbought_klines(self, num_candles=300):
        """Create klines that result in overbought RSI (>70)."""
        # Strong uptrend with consistent gains
        base_price = 40000.0
        closes = []
        
        for i in range(num_candles):
            # Consistent upward movement
            price = base_price + (i * 50) + np.random.normal(0, 20)
            closes.append(price)
        
        closes = np.array(closes)
        highs = closes + np.abs(np.random.normal(50, 20, num_candles))
        lows = closes - np.abs(np.random.normal(30, 10, num_candles))
        opens = np.roll(closes, 1)
        opens[0] = closes[0]
        
        klines = []
        for i in range(num_candles):
            klines.append([
                1640000000000 + (i * 900000),
                str(opens[i]),
                str(highs[i]),
                str(lows[i]),
                str(closes[i]),
                "1000.0",
                1640000900000 + (i * 900000),
                "45000000.0",
                1000,
                "500.0",
                "22500000.0",
                "0"
            ])
        
        return klines
    
    def _create_oversold_klines(self, num_candles=300):
        """Create klines that result in oversold RSI (<30)."""
        # Strong downtrend with consistent losses
        base_price = 3000.0
        closes = []
        
        for i in range(num_candles):
            # Consistent downward movement
            price = base_price - (i * 5) + np.random.normal(0, 5)
            closes.append(price)
        
        closes = np.array(closes)
        highs = closes + np.abs(np.random.normal(10, 5, num_candles))
        lows = closes - np.abs(np.random.normal(15, 5, num_candles))
        opens = np.roll(closes, 1)
        opens[0] = closes[0]
        
        klines = []
        for i in range(num_candles):
            klines.append([
                1640000000000 + (i * 900000),
                str(opens[i]),
                str(highs[i]),
                str(lows[i]),
                str(closes[i]),
                "5000.0",
                1640000900000 + (i * 900000),
                "12500000.0",
                2000,
                "2500.0",
                "6250000.0",
                "0"
            ])
        
        return klines
    
    def _create_high_volatility_klines(self, num_candles=300):
        """Create klines with high volatility (high ATR)."""
        base_price = 45000.0
        closes = []
        
        for i in range(num_candles):
            # High volatility with large swings
            price = base_price + np.random.normal(0, 1000)
            closes.append(price)
        
        closes = np.array(closes)
        # Large high-low ranges
        highs = closes + np.abs(np.random.normal(500, 200, num_candles))
        lows = closes - np.abs(np.random.normal(500, 200, num_candles))
        opens = np.roll(closes, 1)
        opens[0] = closes[0]
        
        klines = []
        for i in range(num_candles):
            klines.append([
                1640000000000 + (i * 900000),
                str(opens[i]),
                str(highs[i]),
                str(lows[i]),
                str(closes[i]),
                "1000.0",
                1640000900000 + (i * 900000),
                "45000000.0",
                1000,
                "500.0",
                "22500000.0",
                "0"
            ])
        
        return klines
