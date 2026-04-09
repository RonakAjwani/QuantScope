"""
QuantScope — Pydantic Schemas for Data Pipeline & EDA
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


# ── Request Schemas ──

class FetchRequest(BaseModel):
    """Request to fetch OHLCV data for a ticker."""
    ticker: str = Field(..., description="Ticker symbol (e.g., RELIANCE.NS, AAPL)")
    start_date: Optional[str] = Field(None, description="Start date (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="End date (YYYY-MM-DD)")
    period: Optional[str] = Field(None, description="yfinance period (1mo, 3mo, 1y, 5y, max)")


class EDARequest(BaseModel):
    """Request for EDA computation parameters."""
    ticker: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    rolling_window: int = Field(default=20, ge=5, le=252)
    acf_lags: int = Field(default=40, ge=5, le=100)


# ── Response Schemas ──

class TickerInfo(BaseModel):
    """Basic ticker information."""
    symbol: str
    name: str
    exchange: Optional[str] = None
    asset_type: Optional[str] = None
    currency: Optional[str] = None


class OHLCVData(BaseModel):
    """OHLCV data response."""
    ticker: str
    dates: list[str]
    open: list[float]
    high: list[float]
    low: list[float]
    close: list[float]
    volume: list[float]
    total_rows: int
    date_range: dict[str, str]


class RollingStats(BaseModel):
    """Rolling statistics for a series."""
    dates: list[str]
    rolling_mean: list[Optional[float]]
    rolling_std: list[Optional[float]]
    rolling_min: list[Optional[float]]
    rolling_max: list[Optional[float]]
    window: int


class DistributionStats(BaseModel):
    """Distribution statistics for returns."""
    mean: float
    std: float
    skewness: float
    kurtosis: float
    min_val: float
    max_val: float
    percentiles: dict[str, float]
    histogram_bins: list[float]
    histogram_counts: list[int]
    annualized_volatility: float
    annualized_return: float


class VolatilityClustering(BaseModel):
    """Volatility clustering analysis results."""
    dates: list[str]
    squared_returns: list[float]
    rolling_volatility: list[Optional[float]]
    autocorr_squared_returns: float
    ljung_box_stat: float
    ljung_box_pvalue: float
    is_clustered: bool


class ACFPACFData(BaseModel):
    """ACF and PACF analysis results."""
    lags: list[int]
    acf_values: list[float]
    pacf_values: list[float]
    confidence_interval: float
    significant_acf_lags: list[int]
    significant_pacf_lags: list[int]


class MissingDataReport(BaseModel):
    """Missing data analysis."""
    total_rows: int
    columns: dict[str, dict]  # column -> {missing_count, missing_pct, gaps}


class OutlierReport(BaseModel):
    """Outlier detection results."""
    method: str
    column: str
    total_points: int
    outlier_count: int
    outlier_pct: float
    outlier_dates: list[str]
    outlier_values: list[float]
    lower_bound: float
    upper_bound: float


class DataQualityReport(BaseModel):
    """Overall data quality report."""
    ticker: str
    total_rows: int
    date_range: dict[str, str]
    completeness_pct: float
    missing_data: MissingDataReport
    outliers: list[OutlierReport]
    trading_days_gaps: list[dict]
    quality_score: float  # 0-100


class EDAResponse(BaseModel):
    """Full EDA analysis response."""
    ticker: str
    distribution: DistributionStats
    rolling_stats: RollingStats
    volatility_clustering: VolatilityClustering
