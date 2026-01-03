"""
Pytest configuration and shared fixtures for unit tests.
"""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.base import Base
from app.models.trading import Trader, Signal, SignalSide, SignalStatus
from app.models.system import ServiceHeartbeat


# Test database setup
@pytest.fixture(scope="function")
def db_session():
    """
    Create an in-memory SQLite database for testing.
    Each test gets a fresh database.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


# Test data fixtures
@pytest.fixture
def sample_trader(db_session):
    """Create a sample trader for testing."""
    trader = Trader(
        encrypted_uid="test_uid_123",
        nickname="CryptoMaster",
        rank=1,
        pnl=52300.00,
        roi=125.50,
        win_rate=72.50,
        total_trades=150,
        followers=5000,
        days_active=180,
        is_active=True,
        last_synced_at=datetime.utcnow(),
    )
    db_session.add(trader)
    db_session.commit()
    db_session.refresh(trader)
    return trader


@pytest.fixture
def sample_long_signal(db_session, sample_trader):
    """Create a sample LONG signal for testing."""
    signal = Signal(
        trader_id=sample_trader.id,
        symbol="BTCUSDT",
        side=SignalSide.LONG,
        entry_price=45000.00,
        stop_loss=44200.00,
        take_profit_1=46500.00,
        take_profit_2=47500.00,
        take_profit_3=48500.00,
        leverage=10,
        status=SignalStatus.PENDING,
        detected_at=datetime.utcnow(),
    )
    db_session.add(signal)
    db_session.commit()
    db_session.refresh(signal)
    return signal


@pytest.fixture
def sample_short_signal(db_session, sample_trader):
    """Create a sample SHORT signal for testing."""
    signal = Signal(
        trader_id=sample_trader.id,
        symbol="ETHUSDT",
        side=SignalSide.SHORT,
        entry_price=2500.00,
        stop_loss=2550.00,
        take_profit_1=2400.00,
        take_profit_2=2350.00,
        take_profit_3=2300.00,
        leverage=5,
        status=SignalStatus.PENDING,
        detected_at=datetime.utcnow(),
    )
    db_session.add(signal)
    db_session.commit()
    db_session.refresh(signal)
    return signal


# Mock market data fixtures
@pytest.fixture
def mock_binance_klines_btc():
    """
    Mock Binance klines (OHLCV) data for BTCUSDT.
    Returns 300 candles with realistic price action.
    """
    import numpy as np
    
    # Generate 300 candles with uptrend
    base_price = 40000.0
    trend = np.linspace(0, 5000, 300)  # Uptrend from 40k to 45k
    noise = np.random.normal(0, 200, 300)  # Random noise
    
    closes = base_price + trend + noise
    highs = closes + np.abs(np.random.normal(100, 50, 300))
    lows = closes - np.abs(np.random.normal(100, 50, 300))
    opens = np.roll(closes, 1)
    opens[0] = closes[0]
    
    # Format as Binance API response
    klines = []
    for i in range(300):
        klines.append([
            1640000000000 + (i * 900000),  # Timestamp (15m intervals)
            str(opens[i]),                   # Open
            str(highs[i]),                   # High
            str(lows[i]),                    # Low
            str(closes[i]),                  # Close
            "1000.0",                        # Volume
            1640000900000 + (i * 900000),   # Close time
            "45000000.0",                    # Quote volume
            1000,                            # Number of trades
            "500.0",                         # Taker buy base volume
            "22500000.0",                    # Taker buy quote volume
            "0"                              # Ignore
        ])
    
    return klines


@pytest.fixture
def mock_binance_klines_eth():
    """
    Mock Binance klines (OHLCV) data for ETHUSDT.
    Returns 300 candles with downtrend.
    """
    import numpy as np
    
    # Generate 300 candles with downtrend
    base_price = 2800.0
    trend = np.linspace(0, -300, 300)  # Downtrend from 2800 to 2500
    noise = np.random.normal(0, 10, 300)
    
    closes = base_price + trend + noise
    highs = closes + np.abs(np.random.normal(5, 2, 300))
    lows = closes - np.abs(np.random.normal(5, 2, 300))
    opens = np.roll(closes, 1)
    opens[0] = closes[0]
    
    # Format as Binance API response
    klines = []
    for i in range(300):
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


@pytest.fixture
def mock_binance_ticker_btc():
    """Mock Binance ticker data for BTCUSDT."""
    return {
        "symbol": "BTCUSDT",
        "price": "45000.00",
        "priceChange": "1000.00",
        "priceChangePercent": "2.27",
        "weightedAvgPrice": "44500.00",
        "prevClosePrice": "44000.00",
        "lastPrice": "45000.00",
        "lastQty": "0.1",
        "bidPrice": "44999.00",
        "askPrice": "45001.00",
        "openPrice": "44000.00",
        "highPrice": "45500.00",
        "lowPrice": "43500.00",
        "volume": "50000.0",
        "quoteVolume": "2250000000.0",
        "openTime": 1640000000000,
        "closeTime": 1640086400000,
        "firstId": 1000000,
        "lastId": 2000000,
        "count": 1000000
    }


@pytest.fixture
def mock_gpt_response_approve():
    """Mock GPT-4o response for APPROVE decision."""
    return {
        "id": "chatcmpl-123",
        "object": "chat.completion",
        "created": 1640000000,
        "model": "gpt-4o",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": '{"decision": "APPROVE", "confidence": 0.92, "reasoning": "Strong trader with 72.5% win rate and excellent ROI. Technical setup is solid with price in clear uptrend above EMA200, RSI in healthy range, and well-placed stop loss. Risk/reward ratio of 1.88 is favorable."}'
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 500,
            "completion_tokens": 100,
            "total_tokens": 600
        }
    }


@pytest.fixture
def mock_gpt_response_reject():
    """Mock GPT-4o response for REJECT decision."""
    return {
        "id": "chatcmpl-456",
        "object": "chat.completion",
        "created": 1640000000,
        "model": "gpt-4o",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": '{"decision": "REJECT", "confidence": 0.45, "reasoning": "Trader win rate is acceptable but technical setup is weak. Price is below EMA200 indicating downtrend, and RSI is in oversold territory. Entry timing is poor."}'
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 500,
            "completion_tokens": 80,
            "total_tokens": 580
        }
    }


@pytest.fixture
def mock_gpt_response_low_confidence():
    """Mock GPT-4o response with low confidence (below threshold)."""
    return {
        "id": "chatcmpl-789",
        "object": "chat.completion",
        "created": 1640000000,
        "model": "gpt-4o",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": '{"decision": "APPROVE", "confidence": 0.78, "reasoning": "Trader has good performance metrics but technical setup shows mixed signals. RSI is neutral and price is near EMA200. Moderate confidence in this signal."}'
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 500,
            "completion_tokens": 90,
            "total_tokens": 590
        }
    }


# Mock TA results fixtures
@pytest.fixture
def mock_ta_results_passed():
    """Mock TA prefilter results (all checks passed)."""
    return {
        "signal_id": 1,
        "symbol": "BTCUSDT",
        "side": "LONG",
        "checks": {
            "rsi": {
                "indicator": "RSI",
                "value": 55.23,
                "threshold_oversold": 30.0,
                "threshold_overbought": 70.0,
                "passed": True,
                "reason": "RSI not overbought"
            },
            "ema200": {
                "indicator": "EMA200",
                "ema_value": 43000.50,
                "current_price": 45000.00,
                "distance_percent": 4.65,
                "passed": True,
                "reason": "Price above EMA200 (uptrend)"
            },
            "atr": {
                "indicator": "ATR",
                "atr_value": 500.25,
                "atr_multiplier": 1.5,
                "sl_distance": 800.00,
                "sl_distance_percent": 1.78,
                "min_sl_distance": 750.38,
                "min_sl_distance_percent": 1.67,
                "passed": True,
                "reason": "SL distance (1.78%) > ATR threshold (1.67%)"
            }
        },
        "passed": True,
        "reason": None
    }


@pytest.fixture
def mock_ta_results_failed_rsi():
    """Mock TA prefilter results (RSI check failed)."""
    return {
        "signal_id": 1,
        "symbol": "BTCUSDT",
        "side": "LONG",
        "checks": {
            "rsi": {
                "indicator": "RSI",
                "value": 75.00,
                "threshold_oversold": 30.0,
                "threshold_overbought": 70.0,
                "passed": False,
                "reason": "RSI overbought (75.00 > 70.00)"
            }
        },
        "passed": False,
        "reason": "RSI overbought (75.00 > 70.00)"
    }
