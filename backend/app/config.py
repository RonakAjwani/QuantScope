"""
QuantScope — Application Configuration
"""

from pathlib import Path
from pydantic import BaseModel


# ── Paths ──
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
TEMPLATES_DIR = BASE_DIR / "templates"
MODELS_DIR = BASE_DIR / "saved_models"

# Ensure directories exist
for _dir in [DATA_DIR, REPORTS_DIR, TEMPLATES_DIR, MODELS_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)


# ── Settings ──
class Settings(BaseModel):
    """Global application settings."""

    app_name: str = "QuantScope"
    app_version: str = "1.0.0"
    debug: bool = True

    # Data pipeline
    default_data_period: str = "5y"  # yfinance period if no dates given
    parquet_compression: str = "snappy"

    # ML signal defaults
    signal_forward_days: int = 5  # days ahead for return calculation
    signal_buy_threshold: float = 0.01  # +1% for buy
    signal_sell_threshold: float = -0.01  # -1% for sell

    # Backtesting
    initial_capital: float = 100_000.0
    monte_carlo_permutations: int = 1_000

    # Forecasting
    default_forecast_horizon: int = 30  # days

    # CORS
    frontend_url: str = "http://localhost:3000"


settings = Settings()
