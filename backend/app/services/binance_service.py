"""
Binance API Service

Fetches real-time market data from Binance Futures API.
"""
import logging
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.trading import MarketSnapshot

logger = logging.getLogger(__name__)


class BinanceService:
    """Service for Binance Futures API integration."""
    
    BASE_URL = "https://fapi.binance.com"
    
    def __init__(self, db: Session):
        """
        Initialize BinanceService.
        
        Args:
            db: Database session
        """
        self.db = db
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
        })
    
    def get_ticker_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current ticker price for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
        
        Returns:
            Ticker data dictionary or None
        
        Example response:
        {
            "symbol": "BTCUSDT",
            "price": "42500.50",
            "time": 1704278400000
        }
        """
        url = f"{self.BASE_URL}/fapi/v1/ticker/price"
        params = {"symbol": symbol}
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Fetched ticker price for {symbol}: {data['price']}")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching ticker price for {symbol}: {e}")
            return None
    
    def get_all_ticker_prices(self) -> List[Dict[str, Any]]:
        """
        Get current ticker prices for all symbols.
        
        Returns:
            List of ticker data dictionaries
        
        Example response:
        [
            {"symbol": "BTCUSDT", "price": "42500.50", "time": 1704278400000},
            {"symbol": "ETHUSDT", "price": "2250.30", "time": 1704278400000},
            ...
        ]
        """
        url = f"{self.BASE_URL}/fapi/v1/ticker/price"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Fetched {len(data)} ticker prices")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching all ticker prices: {e}")
            return []
    
    def get_klines(
        self,
        symbol: str,
        interval: str = "1m",
        limit: int = 100,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[List[Any]]:
        """
        Get kline/candlestick data (OHLCV).
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
            interval: Kline interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)
            limit: Number of klines to fetch (max 1500)
            start_time: Start time in milliseconds
            end_time: End time in milliseconds
        
        Returns:
            List of kline data arrays
        
        Example response:
        [
            [
                1704278400000,      # Open time
                "42000.00",         # Open
                "42500.00",         # High
                "41800.00",         # Low
                "42300.00",         # Close
                "1234.56",          # Volume
                1704278459999,      # Close time
                "52345678.90",      # Quote asset volume
                5678,               # Number of trades
                "617.28",           # Taker buy base asset volume
                "26123456.78",      # Taker buy quote asset volume
                "0"                 # Ignore
            ],
            ...
        ]
        """
        url = f"{self.BASE_URL}/fapi/v1/klines"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Fetched {len(data)} klines for {symbol} ({interval})")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching klines for {symbol}: {e}")
            return []
    
    def get_24h_ticker(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get 24-hour ticker statistics for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
        
        Returns:
            24h ticker data dictionary or None
        
        Example response:
        {
            "symbol": "BTCUSDT",
            "priceChange": "500.00",
            "priceChangePercent": "1.20",
            "weightedAvgPrice": "42000.00",
            "lastPrice": "42500.00",
            "lastQty": "0.05",
            "openPrice": "42000.00",
            "highPrice": "43000.00",
            "lowPrice": "41500.00",
            "volume": "12345.67",
            "quoteVolume": "520000000.00",
            "openTime": 1704192000000,
            "closeTime": 1704278400000,
            "firstId": 123456789,
            "lastId": 123567890,
            "count": 111101
        }
        """
        url = f"{self.BASE_URL}/fapi/v1/ticker/24hr"
        params = {"symbol": symbol}
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Fetched 24h ticker for {symbol}")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching 24h ticker for {symbol}: {e}")
            return None
    
    def get_funding_rate(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current funding rate for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
        
        Returns:
            Funding rate data dictionary or None
        
        Example response:
        {
            "symbol": "BTCUSDT",
            "fundingRate": "0.00010000",
            "fundingTime": 1704278400000,
            "time": 1704278350000
        }
        """
        url = f"{self.BASE_URL}/fapi/v1/premiumIndex"
        params = {"symbol": symbol}
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Fetched funding rate for {symbol}: {data['fundingRate']}")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching funding rate for {symbol}: {e}")
            return None
    
    def get_open_interest(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current open interest for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
        
        Returns:
            Open interest data dictionary or None
        
        Example response:
        {
            "openInterest": "12345.67",
            "symbol": "BTCUSDT",
            "time": 1704278400000
        }
        """
        url = f"{self.BASE_URL}/fapi/v1/openInterest"
        params = {"symbol": symbol}
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Fetched open interest for {symbol}: {data['openInterest']}")
            return data
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching open interest for {symbol}: {e}")
            return None
    
    def store_market_snapshot(
        self,
        symbol: str,
        price: float,
        volume_24h: Optional[float] = None,
        change_24h_percent: Optional[float] = None,
        funding_rate: Optional[float] = None,
        open_interest: Optional[float] = None,
        ohlcv_1m: Optional[List[Any]] = None,
        ohlcv_5m: Optional[List[Any]] = None,
        ohlcv_15m: Optional[List[Any]] = None,
    ) -> MarketSnapshot:
        """
        Store market snapshot in database.
        
        Args:
            symbol: Trading pair symbol
            price: Current price
            volume_24h: 24-hour volume
            change_24h_percent: 24-hour price change percentage
            funding_rate: Current funding rate
            open_interest: Current open interest
            ohlcv_1m: 1-minute OHLCV data
            ohlcv_5m: 5-minute OHLCV data
            ohlcv_15m: 15-minute OHLCV data
        
        Returns:
            Created MarketSnapshot object
        """
        snapshot = MarketSnapshot(
            symbol=symbol,
            source="binance",
            ts=datetime.utcnow(),
            price=price,
            volume_24h=volume_24h,
            change_24h_percent=change_24h_percent,
            funding_rate=funding_rate,
            open_interest=open_interest,
            ohlcv_jsonb={
                "1m": ohlcv_1m[-1] if ohlcv_1m else None,  # Latest candle
                "5m": ohlcv_5m[-1] if ohlcv_5m else None,
                "15m": ohlcv_15m[-1] if ohlcv_15m else None,
            },
        )
        
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        
        logger.debug(f"Stored market snapshot for {symbol}: ${price}")
        return snapshot
    
    def fetch_and_store_symbol(self, symbol: str) -> Optional[MarketSnapshot]:
        """
        Fetch all market data for a symbol and store in database.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
        
        Returns:
            Created MarketSnapshot or None on error
        """
        try:
            # Fetch ticker price
            ticker = self.get_ticker_price(symbol)
            if not ticker:
                return None
            
            price = float(ticker["price"])
            
            # Fetch 24h ticker
            ticker_24h = self.get_24h_ticker(symbol)
            volume_24h = float(ticker_24h["volume"]) if ticker_24h else None
            change_24h_percent = float(ticker_24h["priceChangePercent"]) if ticker_24h else None
            
            # Fetch funding rate
            funding = self.get_funding_rate(symbol)
            funding_rate = float(funding["fundingRate"]) if funding else None
            
            # Fetch open interest
            oi = self.get_open_interest(symbol)
            open_interest = float(oi["openInterest"]) if oi else None
            
            # Fetch OHLCV data
            ohlcv_1m = self.get_klines(symbol, interval="1m", limit=100)
            ohlcv_5m = self.get_klines(symbol, interval="5m", limit=100)
            ohlcv_15m = self.get_klines(symbol, interval="15m", limit=100)
            
            # Store snapshot
            snapshot = self.store_market_snapshot(
                symbol=symbol,
                price=price,
                volume_24h=volume_24h,
                change_24h_percent=change_24h_percent,
                funding_rate=funding_rate,
                open_interest=open_interest,
                ohlcv_1m=ohlcv_1m,
                ohlcv_5m=ohlcv_5m,
                ohlcv_15m=ohlcv_15m,
            )
            
            logger.info(f"Fetched and stored market data for {symbol}")
            return snapshot
        
        except Exception as e:
            logger.error(f"Error fetching and storing data for {symbol}: {e}", exc_info=True)
            return None
    
    def get_active_symbols(self) -> List[str]:
        """
        Get list of active symbols from signals.
        
        Returns:
            List of unique symbol strings
        """
        from app.models.trading import Signal, SignalStatus
        
        symbols = (
            self.db.query(Signal.symbol)
            .filter(Signal.status == SignalStatus.ACTIVE)
            .distinct()
            .all()
        )
        
        return [s[0] for s in symbols]
    
    def fetch_all_active_symbols(self) -> Dict[str, Any]:
        """
        Fetch market data for all active symbols.
        
        Returns:
            Results dictionary with counts
        """
        symbols = self.get_active_symbols()
        
        if not symbols:
            logger.info("No active symbols found")
            return {
                "success": True,
                "symbols_fetched": 0,
                "snapshots_created": 0,
            }
        
        snapshots_created = 0
        
        for symbol in symbols:
            snapshot = self.fetch_and_store_symbol(symbol)
            if snapshot:
                snapshots_created += 1
        
        logger.info(f"Fetched market data for {len(symbols)} symbols, created {snapshots_created} snapshots")
        
        return {
            "success": True,
            "symbols_fetched": len(symbols),
            "snapshots_created": snapshots_created,
        }
