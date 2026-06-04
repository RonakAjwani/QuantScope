"""
QuantScope — Application Configuration

Loads settings from environment variables and .env file.
Uses pydantic-settings for type-safe configuration.
"""

import os
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings


# ── Paths ──
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
TEMPLATES_DIR = BASE_DIR / "templates"
MODELS_DIR = BASE_DIR / "saved_models"

# Ensure directories exist
for _dir in [DATA_DIR, REPORTS_DIR, TEMPLATES_DIR, MODELS_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """
    Global application settings.

    Values are loaded from environment variables and .env file.
    Environment variables take precedence over .env values.
    """

    app_name: str = "QuantScope"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, description="Enable debug mode (exposes docs, stack traces)")
    log_level: str = Field(default="INFO", description="Logging level")

    # CORS — comma-separated origins
    frontend_url: str = Field(
        default="http://localhost:3000",
        description="Primary frontend URL (also added to CORS origins)",
    )
    allowed_origins: str = Field(
        default="",
        description="Comma-separated additional CORS origins",
    )

    # Data pipeline
    default_data_period: str = "5y"
    parquet_compression: str = "snappy"

    # ML signal defaults
    signal_forward_days: int = 5
    signal_buy_threshold: float = 0.01
    signal_sell_threshold: float = -0.01

    # Backtesting
    initial_capital: float = 100_000.0
    monte_carlo_permutations: int = 1_000

    # Forecasting
    default_forecast_horizon: int = 30

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }

    @property
    def cors_origins(self) -> list[str]:
        """Return all allowed CORS origins as a list."""
        origins = [self.frontend_url]
        if self.allowed_origins:
            origins.extend(
                o.strip() for o in self.allowed_origins.split(",") if o.strip()
            )
        return origins


settings = Settings()
