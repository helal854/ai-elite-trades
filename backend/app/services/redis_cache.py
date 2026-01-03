"""
Redis Cache Service

Provides caching layer for market data with TTL and compression.
"""
import json
import logging
import redis
from typing import Any, Optional, Dict, List
from datetime import timedelta

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    """Redis caching service for market data."""
    
    def __init__(self):
        """Initialize Redis connection."""
        try:
            self.redis_client = redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
            )
            # Test connection
            self.redis_client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    def _make_key(self, prefix: str, identifier: str) -> str:
        """
        Create Redis key with namespace.
        
        Args:
            prefix: Key prefix (e.g., "price", "ohlcv", "ticker")
            identifier: Unique identifier (e.g., symbol)
        
        Returns:
            Namespaced key string
        """
        return f"elite_trades:market:{prefix}:{identifier}"
    
    def get(self, prefix: str, identifier: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            prefix: Key prefix
            identifier: Unique identifier
        
        Returns:
            Cached value or None
        """
        if not self.redis_client:
            return None
        
        try:
            key = self._make_key(prefix, identifier)
            value = self.redis_client.get(key)
            
            if value:
                logger.debug(f"Cache HIT: {key}")
                return json.loads(value)
            else:
                logger.debug(f"Cache MISS: {key}")
                return None
        
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None
    
    def set(
        self,
        prefix: str,
        identifier: str,
        value: Any,
        ttl_seconds: int = 30,
    ) -> bool:
        """
        Set value in cache with TTL.
        
        Args:
            prefix: Key prefix
            identifier: Unique identifier
            value: Value to cache (will be JSON serialized)
            ttl_seconds: Time-to-live in seconds (default: 30s)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False
        
        try:
            key = self._make_key(prefix, identifier)
            serialized = json.dumps(value)
            
            self.redis_client.setex(
                name=key,
                time=ttl_seconds,
                value=serialized,
            )
            
            logger.debug(f"Cache SET: {key} (TTL: {ttl_seconds}s)")
            return True
        
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
            return False
    
    def delete(self, prefix: str, identifier: str) -> bool:
        """
        Delete value from cache.
        
        Args:
            prefix: Key prefix
            identifier: Unique identifier
        
        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False
        
        try:
            key = self._make_key(prefix, identifier)
            self.redis_client.delete(key)
            logger.debug(f"Cache DELETE: {key}")
            return True
        
        except Exception as e:
            logger.error(f"Error deleting from cache: {e}")
            return False
    
    def get_many(self, prefix: str, identifiers: List[str]) -> Dict[str, Any]:
        """
        Get multiple values from cache.
        
        Args:
            prefix: Key prefix
            identifiers: List of unique identifiers
        
        Returns:
            Dictionary mapping identifiers to cached values
        """
        if not self.redis_client or not identifiers:
            return {}
        
        try:
            keys = [self._make_key(prefix, identifier) for identifier in identifiers]
            values = self.redis_client.mget(keys)
            
            result = {}
            for identifier, value in zip(identifiers, values):
                if value:
                    result[identifier] = json.loads(value)
            
            logger.debug(f"Cache MGET: {len(result)}/{len(identifiers)} hits")
            return result
        
        except Exception as e:
            logger.error(f"Error getting multiple from cache: {e}")
            return {}
    
    def set_many(
        self,
        prefix: str,
        items: Dict[str, Any],
        ttl_seconds: int = 30,
    ) -> bool:
        """
        Set multiple values in cache with TTL.
        
        Args:
            prefix: Key prefix
            items: Dictionary mapping identifiers to values
            ttl_seconds: Time-to-live in seconds (default: 30s)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client or not items:
            return False
        
        try:
            pipeline = self.redis_client.pipeline()
            
            for identifier, value in items.items():
                key = self._make_key(prefix, identifier)
                serialized = json.dumps(value)
                pipeline.setex(name=key, time=ttl_seconds, value=serialized)
            
            pipeline.execute()
            logger.debug(f"Cache MSET: {len(items)} items (TTL: {ttl_seconds}s)")
            return True
        
        except Exception as e:
            logger.error(f"Error setting multiple in cache: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys matching a pattern.
        
        Args:
            pattern: Redis key pattern (e.g., "elite_trades:market:price:*")
        
        Returns:
            Number of keys deleted
        """
        if not self.redis_client:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                count = self.redis_client.delete(*keys)
                logger.info(f"Cache CLEAR: {count} keys deleted (pattern: {pattern})")
                return count
            return 0
        
        except Exception as e:
            logger.error(f"Error clearing cache pattern: {e}")
            return 0
    
    # Market data specific methods
    
    def get_price(self, symbol: str) -> Optional[float]:
        """
        Get cached price for a symbol.
        
        Args:
            symbol: Trading pair symbol
        
        Returns:
            Price as float or None
        """
        data = self.get("price", symbol)
        return float(data["price"]) if data else None
    
    def set_price(self, symbol: str, price: float, ttl_seconds: int = 30) -> bool:
        """
        Cache price for a symbol.
        
        Args:
            symbol: Trading pair symbol
            price: Current price
            ttl_seconds: Time-to-live in seconds (default: 30s)
        
        Returns:
            True if successful
        """
        return self.set("price", symbol, {"price": price}, ttl_seconds)
    
    def get_ticker_24h(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get cached 24h ticker data for a symbol.
        
        Args:
            symbol: Trading pair symbol
        
        Returns:
            Ticker data dictionary or None
        """
        return self.get("ticker_24h", symbol)
    
    def set_ticker_24h(
        self,
        symbol: str,
        ticker_data: Dict[str, Any],
        ttl_seconds: int = 60,
    ) -> bool:
        """
        Cache 24h ticker data for a symbol.
        
        Args:
            symbol: Trading pair symbol
            ticker_data: Ticker data dictionary
            ttl_seconds: Time-to-live in seconds (default: 60s)
        
        Returns:
            True if successful
        """
        return self.set("ticker_24h", symbol, ticker_data, ttl_seconds)
    
    def get_ohlcv(self, symbol: str, interval: str) -> Optional[List[Any]]:
        """
        Get cached OHLCV data for a symbol and interval.
        
        Args:
            symbol: Trading pair symbol
            interval: Kline interval (1m, 5m, 15m, etc.)
        
        Returns:
            OHLCV data list or None
        """
        identifier = f"{symbol}:{interval}"
        return self.get("ohlcv", identifier)
    
    def set_ohlcv(
        self,
        symbol: str,
        interval: str,
        ohlcv_data: List[Any],
        ttl_seconds: int = 60,
    ) -> bool:
        """
        Cache OHLCV data for a symbol and interval.
        
        Args:
            symbol: Trading pair symbol
            interval: Kline interval (1m, 5m, 15m, etc.)
            ohlcv_data: OHLCV data list
            ttl_seconds: Time-to-live in seconds (default: 60s)
        
        Returns:
            True if successful
        """
        identifier = f"{symbol}:{interval}"
        return self.set("ohlcv", identifier, ohlcv_data, ttl_seconds)
    
    def get_funding_rate(self, symbol: str) -> Optional[float]:
        """
        Get cached funding rate for a symbol.
        
        Args:
            symbol: Trading pair symbol
        
        Returns:
            Funding rate as float or None
        """
        data = self.get("funding", symbol)
        return float(data["fundingRate"]) if data else None
    
    def set_funding_rate(
        self,
        symbol: str,
        funding_rate: float,
        ttl_seconds: int = 300,
    ) -> bool:
        """
        Cache funding rate for a symbol.
        
        Args:
            symbol: Trading pair symbol
            funding_rate: Current funding rate
            ttl_seconds: Time-to-live in seconds (default: 300s = 5min)
        
        Returns:
            True if successful
        """
        return self.set("funding", symbol, {"fundingRate": funding_rate}, ttl_seconds)
    
    def get_open_interest(self, symbol: str) -> Optional[float]:
        """
        Get cached open interest for a symbol.
        
        Args:
            symbol: Trading pair symbol
        
        Returns:
            Open interest as float or None
        """
        data = self.get("oi", symbol)
        return float(data["openInterest"]) if data else None
    
    def set_open_interest(
        self,
        symbol: str,
        open_interest: float,
        ttl_seconds: int = 60,
    ) -> bool:
        """
        Cache open interest for a symbol.
        
        Args:
            symbol: Trading pair symbol
            open_interest: Current open interest
            ttl_seconds: Time-to-live in seconds (default: 60s)
        
        Returns:
            True if successful
        """
        return self.set("oi", symbol, {"openInterest": open_interest}, ttl_seconds)
    
    def get_all_prices(self, symbols: List[str]) -> Dict[str, float]:
        """
        Get cached prices for multiple symbols.
        
        Args:
            symbols: List of trading pair symbols
        
        Returns:
            Dictionary mapping symbols to prices
        """
        data = self.get_many("price", symbols)
        return {symbol: float(item["price"]) for symbol, item in data.items()}
    
    def set_all_prices(
        self,
        prices: Dict[str, float],
        ttl_seconds: int = 30,
    ) -> bool:
        """
        Cache prices for multiple symbols.
        
        Args:
            prices: Dictionary mapping symbols to prices
            ttl_seconds: Time-to-live in seconds (default: 30s)
        
        Returns:
            True if successful
        """
        items = {symbol: {"price": price} for symbol, price in prices.items()}
        return self.set_many("price", items, ttl_seconds)
    
    def clear_all_market_data(self) -> int:
        """
        Clear all cached market data.
        
        Returns:
            Number of keys deleted
        """
        return self.clear_pattern("elite_trades:market:*")


# Global cache instance
cache = RedisCache()
