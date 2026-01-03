"""
Configuration management using Pydantic Settings.
All environment variables are loaded and validated here.
"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="allow"
    )
    
    # Application
    app_env: str = "development"
    app_secret: str
    fernet_key: str
    base_url: str = "http://localhost:8000"
    
    # Database
    database_url: str
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Telegram
    telegram_bot_token: str
    telegram_admin_chat_id: str
    telegram_group_chat_id: str
    telegram_topics_enabled: bool = True
    
    # RapidAPI
    rapidapi_key: str
    rapidapi_host: str = "binance-futures-leaderboard1.p.rapidapi.com"
    
    # OpenAI
    openai_api_key: str
    openai_model: str = "gpt-4o"
    openai_timeout_sec: int = 5
    openai_min_confidence: float = 0.85
    openai_temperature: float = 0.2
    openai_max_tokens: int = 1000
    
    # Binance
    binance_api_base_url: str = "https://fapi.binance.com"
    
    # OKX
    okx_api_base_url: str = "https://www.okx.com"
    
    # NOWPayments
    nowpayments_api_key: str
    nowpayments_ipn_secret: str
    nowpayments_base_url: str = "https://api.nowpayments.io"
    
    # Worker Intervals
    ingest_interval_sec: int = 60
    monitor_interval_sec: int = 10
    outbox_poll_sec: int = 2
    
    # Signal Detection Thresholds
    open_min_qty: float = 0.01
    close_qty_threshold: float = 0.001
    min_increase_pct: float = 0.08
    min_entry_shift_pct: float = 0.004
    
    # Trader Filters
    top_n_traders: int = 50
    win_rate_min: float = 0.65
    days_active_min: int = 30
    
    # Binance Profile URL Template
    binance_trader_profile_url_template: str = (
        "https://www.binance.com/en/futures-activity/leaderboard/user?encryptedUid={uid}"
    )
    
    # Outbox Retry Configuration
    outbox_max_retries: int = 5
    outbox_initial_backoff_sec: int = 2
    outbox_max_backoff_sec: int = 300
    
    # Circuit Breaker
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_timeout_sec: int = 60
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env.lower() == "development"


# Global settings instance
settings = Settings()
