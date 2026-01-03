"""Celery application configuration."""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "elite_trades",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.ingestion",
        "app.workers.signal_engine",
        "app.workers.market_data",
        "app.workers.gpt_decision",
        "app.workers.trade_monitor",
        "app.workers.telegram_dispatcher",
    ]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=240,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Celery Beat schedule
celery_app.conf.beat_schedule = {
    # Ingestion: Every 60 seconds
    "ingestion-sync-traders-and-positions": {
        "task": "ingestion.sync_traders_and_positions",
        "schedule": 60.0,
    },
    
    # Market Data: Every 30 seconds
    "market-data-fetch": {
        "task": "market_data.fetch_market_data",
        "schedule": 30.0,
    },
    
    # Trade Monitor: Every 10 seconds
    "trade-monitor-active-signals": {
        "task": "trade_monitor.monitor_active_signals",
        "schedule": 10.0,
    },
    
    # Telegram Dispatcher: Every 2 seconds
    "telegram-dispatcher-process-outbox": {
        "task": "telegram_dispatcher.process_outbox",
        "schedule": 2.0,
    },
    
    # Outbox Maintenance: Every 5 minutes
    "outbox-release-stale-locks": {
        "task": "telegram_dispatcher.release_stale_locks",
        "schedule": 300.0,
    },
}
