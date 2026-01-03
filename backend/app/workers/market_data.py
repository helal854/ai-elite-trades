"""
Market Data Worker

Fetches real-time market data from Binance and caches in Redis.
Runs every 30 seconds via Celery Beat.
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.binance_service import BinanceService
from app.services.redis_cache import cache
from app.workers.celery_app import celery_app
from app.workers.utils import update_heartbeat

logger = logging.getLogger(__name__)


@celery_app.task(name="market_data.fetch_market_data")
def fetch_market_data_task() -> Dict[str, Any]:
    """
    Celery task to fetch market data from Binance and cache in Redis.
    
    Workflow:
    1. Get list of active symbols from signals
    2. Check Redis cache for recent data
    3. Fetch missing data from Binance API
    4. Cache data in Redis with appropriate TTL
    5. Store snapshots in database
    
    Returns:
        Results dictionary with counts
    """
    db = next(get_db())
    
    try:
        # Update heartbeat
        update_heartbeat(
            db,
            service_name="market_data",
            status="running",
            meta={"step": "starting"},
        )
        
        # Initialize services
        binance = BinanceService(db)
        
        # Get active symbols
        symbols = binance.get_active_symbols()
        
        if not symbols:
            logger.info("No active symbols found, skipping market data fetch")
            update_heartbeat(
                db,
                service_name="market_data",
                status="running",
                meta={"step": "completed", "symbols_fetched": 0},
            )
            return {
                "success": True,
                "symbols_fetched": 0,
                "cache_hits": 0,
                "api_calls": 0,
                "snapshots_created": 0,
            }
        
        logger.info(f"Fetching market data for {len(symbols)} active symbols")
        
        # Check cache for prices
        cached_prices = cache.get_all_prices(symbols)
        cache_hits = len(cached_prices)
        
        # Determine which symbols need API calls
        symbols_to_fetch = [s for s in symbols if s not in cached_prices]
        
        logger.info(f"Cache hits: {cache_hits}/{len(symbols)}, API calls needed: {len(symbols_to_fetch)}")
        
        # Fetch data for symbols not in cache
        snapshots_created = 0
        api_calls = 0
        
        for symbol in symbols_to_fetch:
            try:
                # Fetch from Binance API
                snapshot = fetch_symbol_data(db, symbol)
                
                if snapshot:
                    snapshots_created += 1
                    api_calls += 1
                
            except Exception as e:
                logger.error(f"Error fetching data for {symbol}: {e}", exc_info=True)
                continue
        
        # Update heartbeat with results
        update_heartbeat(
            db,
            service_name="market_data",
            status="running",
            meta={
                "step": "completed",
                "symbols_fetched": len(symbols),
                "cache_hits": cache_hits,
                "api_calls": api_calls,
                "snapshots_created": snapshots_created,
                "last_run": datetime.utcnow().isoformat(),
            },
        )
        
        logger.info(
            f"Market data fetch completed: {len(symbols)} symbols, "
            f"{cache_hits} cache hits, {api_calls} API calls, "
            f"{snapshots_created} snapshots created"
        )
        
        return {
            "success": True,
            "symbols_fetched": len(symbols),
            "cache_hits": cache_hits,
            "api_calls": api_calls,
            "snapshots_created": snapshots_created,
        }
    
    except Exception as e:
        logger.error(f"Error in fetch_market_data_task: {e}", exc_info=True)
        
        # Update heartbeat with error
        update_heartbeat(
            db,
            service_name="market_data",
            status="error",
            meta={"error": str(e)},
        )
        
        return {
            "success": False,
            "error": str(e),
        }
    
    finally:
        db.close()


def fetch_symbol_data(db: Session, symbol: str):
    """
    Fetch and cache market data for a single symbol.
    
    Args:
        db: Database session
        symbol: Trading pair symbol
    
    Returns:
        Created MarketSnapshot or None
    """
    binance = BinanceService(db)
    
    try:
        # Fetch ticker price
        ticker = binance.get_ticker_price(symbol)
        if not ticker:
            logger.warning(f"Failed to fetch ticker for {symbol}")
            return None
        
        price = float(ticker["price"])
        
        # Cache price (30s TTL)
        cache.set_price(symbol, price, ttl_seconds=30)
        
        # Fetch 24h ticker
        ticker_24h = binance.get_24h_ticker(symbol)
        if ticker_24h:
            # Cache 24h ticker (60s TTL)
            cache.set_ticker_24h(symbol, ticker_24h, ttl_seconds=60)
            
            volume_24h = float(ticker_24h["volume"])
            change_24h_percent = float(ticker_24h["priceChangePercent"])
        else:
            volume_24h = None
            change_24h_percent = None
        
        # Fetch funding rate
        funding = binance.get_funding_rate(symbol)
        if funding:
            funding_rate = float(funding["fundingRate"])
            # Cache funding rate (5min TTL)
            cache.set_funding_rate(symbol, funding_rate, ttl_seconds=300)
        else:
            funding_rate = None
        
        # Fetch open interest
        oi = binance.get_open_interest(symbol)
        if oi:
            open_interest = float(oi["openInterest"])
            # Cache open interest (60s TTL)
            cache.set_open_interest(symbol, open_interest, ttl_seconds=60)
        else:
            open_interest = None
        
        # Fetch OHLCV data
        ohlcv_1m = fetch_and_cache_ohlcv(binance, symbol, "1m", limit=100, ttl=60)
        ohlcv_5m = fetch_and_cache_ohlcv(binance, symbol, "5m", limit=100, ttl=300)
        ohlcv_15m = fetch_and_cache_ohlcv(binance, symbol, "15m", limit=100, ttl=900)
        
        # Store snapshot in database
        snapshot = binance.store_market_snapshot(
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
        
        logger.info(f"Fetched and cached market data for {symbol}: ${price}")
        return snapshot
    
    except Exception as e:
        logger.error(f"Error fetching symbol data for {symbol}: {e}", exc_info=True)
        return None


def fetch_and_cache_ohlcv(
    binance: BinanceService,
    symbol: str,
    interval: str,
    limit: int = 100,
    ttl: int = 60,
) -> List[Any]:
    """
    Fetch OHLCV data and cache in Redis.
    
    Args:
        binance: BinanceService instance
        symbol: Trading pair symbol
        interval: Kline interval (1m, 5m, 15m, etc.)
        limit: Number of klines to fetch
        ttl: Cache TTL in seconds
    
    Returns:
        OHLCV data list
    """
    # Check cache first
    cached_ohlcv = cache.get_ohlcv(symbol, interval)
    if cached_ohlcv:
        logger.debug(f"Using cached OHLCV for {symbol} {interval}")
        return cached_ohlcv
    
    # Fetch from API
    ohlcv = binance.get_klines(symbol, interval=interval, limit=limit)
    
    if ohlcv:
        # Cache OHLCV data
        cache.set_ohlcv(symbol, interval, ohlcv, ttl_seconds=ttl)
        logger.debug(f"Cached OHLCV for {symbol} {interval}")
    
    return ohlcv
