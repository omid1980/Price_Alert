# src/config/settings.py
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class SymbolConfig(BaseModel):
    """
    Per-symbol configuration.

    Attributes
    ----------
    symbol : str
        Logical symbol used by the app (e.g., "BTCUSDT").
    mexc_symbol : str
        Symbol on MEXC (e.g., "BTC_USDT").
    mt5_symbol : str
        Symbol on MetaTrader 5 (e.g., "BTCUSDm").
    threshold_abs : float
        Absolute price difference threshold to trigger an alert (must be > 0).
    """
    symbol: str = Field(..., min_length=1)
    mexc_symbol: str = Field(..., min_length=1)
    mt5_symbol: str = Field(..., min_length=1)
    threshold_abs: float = Field(..., gt=0)

    @field_validator("symbol", "mexc_symbol", "mt5_symbol")
    @classmethod
    def no_whitespace(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be empty or whitespace")
        return v.strip()


class AppConfig(BaseModel):
    """
    YAML-backed application configuration.

    Attributes
    ----------
    symbols : list[SymbolConfig]
        A non-empty list of symbol mappings and thresholds.
    """
    symbols: List[SymbolConfig]
    # Optional MT5 configuration loaded from YAML
    class Mt5Config(BaseModel):
        account_number: int
        terminal_path: Optional[str] = None
        server: Optional[str] = None

        @field_validator("account_number")
        @classmethod
        def valid_account(cls, v: int) -> int:
            if v <= 0:
                raise ValueError("account_number must be a positive integer")
            return v

    mt5: Optional[Mt5Config] = None

    # Optional Telegram configuration loaded from YAML
    class TelegramConfig(BaseModel):
        bot_token: str
        chat_id: str
        schedule_interval: int = 5

        @field_validator("bot_token", "chat_id")
        @classmethod
        def not_empty(cls, v: str) -> str:
            if not v or not v.strip():
                raise ValueError("must not be empty")
            return v.strip()

    telegram: Optional[TelegramConfig] = None

    @field_validator("symbols")
    @classmethod
    def non_empty(cls, v: List[SymbolConfig]) -> List[SymbolConfig]:
        if not v:
            raise ValueError("symbols list must not be empty")
        return v


class EnvSettings(BaseSettings):
    """
    Environment (.env) settings.

    Attributes
    ----------
    TELEGRAM_BOT_TOKEN : str
        Telegram bot token.
    TELEGRAM_CHAT_ID : str
        Telegram chat ID (string to allow negative IDs / channels).
    SCHEDULE_INTERVAL : int
        Interval in seconds for polling/comparison loop (default 5).
    """
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    SCHEDULE_INTERVAL: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class Settings(BaseModel):
    """
    Combined, validated settings object.
    """
    env: EnvSettings
    app: AppConfig


def _load_yaml(path: Path) -> dict:
    if not path.exists():
        raise ValueError(f"config file not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except Exception as e:
        raise ValueError(f"failed to read YAML config: {path}") from e
    if not isinstance(data, dict):
        raise ValueError("top-level YAML must be a mapping")
    return data


def _load_app_config(config_path: Path) -> AppConfig:
    raw = _load_yaml(config_path)
    try:
        return AppConfig(**raw)
    except ValidationError as e:
        raise ValueError(f"invalid app config in {config_path}:\n{e}") from e


@lru_cache(maxsize=1)
def get_settings(config_path: str = "config.yaml") -> Settings:
    """
    Load and validate settings from .env and YAML, cached as a singleton.

    Parameters
    ----------
    config_path : str
        Path to YAML config (default: "config.yaml").

    Returns
    -------
    Settings
        Combined environment and application settings.

    Raises
    ------
    ValueError
        If files are missing or validation fails.
    """
    env = EnvSettings()
    app = _load_app_config(Path(config_path))

    # If telegram settings exist in YAML and env vars are missing, mirror them into env
    if app.telegram is not None:
        if env.TELEGRAM_BOT_TOKEN is None:
            env.TELEGRAM_BOT_TOKEN = app.telegram.bot_token  # type: ignore[attr-defined]
        if env.TELEGRAM_CHAT_ID is None:
            env.TELEGRAM_CHAT_ID = app.telegram.chat_id  # type: ignore[attr-defined]
        # Prefer env SCHEDULE_INTERVAL if set, otherwise YAML
        if env.SCHEDULE_INTERVAL is None and app.telegram.schedule_interval is not None:  # type: ignore[truthy-bool]
            env.SCHEDULE_INTERVAL = app.telegram.schedule_interval

    return Settings(env=env, app=app)


