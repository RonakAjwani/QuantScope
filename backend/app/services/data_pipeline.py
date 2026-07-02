"""
QuantScope — Data Pipeline & EDA Service
Handles data ingestion via yfinance, Parquet caching, and EDA computations.
"""

import asyncio
import logging
import numpy as np
import pandas as pd
import yfinance as yf
from pathlib import Path
from datetime import datetime, timedelta
from scipy import stats
from statsmodels.tsa.stattools import acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox

from app.config import settings, DATA_DIR

logger = logging.getLogger(__name__)

_YF_TIMEOUT = 10  # seconds — applied via asyncio.wait_for on blocking yfinance calls


async def _yf_with_timeout(func, *args, **kwargs):
    """Run a blocking yfinance function with a timeout.

    yfinance operations are blocking (network I/O). We run them in a
    thread via asyncio.to_thread and enforce a hard timeout via
    asyncio.wait_for to prevent upstream hangs from blocking the API.
    """
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(func, *args, **kwargs),
            timeout=_YF_TIMEOUT,
        )
    except asyncio.TimeoutError:
        raise TimeoutError(
            f"yfinance call timed out after {_YF_TIMEOUT}s"
        )


# ─────────────────────────────────────────────
# DATA INGESTION & CACHING
# ─────────────────────────────────────────────

def _parquet_path(ticker: str) -> Path:
    """Get the Parquet file path for a ticker."""
    safe_name = ticker.replace(".", "_").replace("^", "_").upper()
    return DATA_DIR / f"{safe_name}.parquet"


def _is_cache_fresh(path: Path, max_age_hours: int = 24) -> bool:
    """Check if cached Parquet is fresh enough."""
    if not path.exists():
        return False
    mtime = datetime.fromtimestamp(path.stat().st_mtime)
    return (datetime.now() - mtime) < timedelta(hours=max_age_hours)


async def search_ticker(query: str) -> list[dict]:
    """
    Search for tickers matching a query string.
    Returns list of {symbol, name, exchange, asset_type}.
    """
    try:
        search = yf.Search(query)
        results = []

        # Process quotes from search results
        if hasattr(search, "quotes") and search.quotes:
            for quote in search.quotes[:10]:
                results.append({
                    "symbol": quote.get("symbol", ""),
                    "name": quote.get("shortname", quote.get("longname", "")),
                    "exchange": quote.get("exchange", ""),
                    "asset_type": quote.get("quoteType", ""),
                    "currency": quote.get("currency", ""),
                })

        return results
    except Exception as e:
        # Fallback: try direct ticker lookup
        try:
            ticker = yf.Ticker(query)
            info = ticker.info
            if info and info.get("symbol"):
                return [{
                    "symbol": info.get("symbol", query),
                    "name": info.get("shortName", info.get("longName", "")),
                    "exchange": info.get("exchange", ""),
                    "asset_type": info.get("quoteType", ""),
                    "currency": info.get("currency", ""),
                }]
        except Exception:
            pass
        return []


async def fetch_ohlcv(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
    period: str | None = None,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """
    Fetch OHLCV data via yfinance. Caches to Parquet.

    Priority: start_date/end_date > period > default (5y)
    For intraday periods (1d, 5d), fetches minute-level data directly.
    For longer periods, caches daily bars to Parquet.
    """
    # ─── Intraday periods: fetch directly, no cache ───
    if period and period.lower() in ('1d', '5d'):
        from app.services.exchange_info import is_crypto as _is_crypto
        yf_ticker = yf.Ticker(ticker)
        crypto = _is_crypto(ticker)

        # Crypto trades 24/7 → wider intervals to avoid 700+ candles
        # Stocks have ~6.5h trading session → narrower intervals are fine
        if period.lower() == '1d':
            interval = '15m' if crypto else '5m'
        else:
            interval = '1h' if crypto else '15m'

        df = yf_ticker.history(period=period, interval=interval, auto_adjust=True)

        # Fallback for 1D on regular stocks: if empty (weekend/holiday/after-hours),
        # try broader windows to find the most recent trading session's bars.
        if df.empty and period.lower() == '1d' and not crypto:
            for fb_period, fb_interval in [('5d', '5m'), ('5d', '15m'), ('10d', '15m')]:
                df = yf_ticker.history(period=fb_period, interval=fb_interval, auto_adjust=True)
                if not df.empty:
                    last_date = df.index[-1].date()
                    df = df[df.index.date == last_date]
                    break

        if df.empty:
            raise ValueError(f"No intraday data for {ticker} (period={period})")

        df.columns = [c.lower().replace(" ", "_") for c in df.columns]
        ohlcv_cols = ["open", "high", "low", "close", "volume"]
        available_cols = [c for c in ohlcv_cols if c in df.columns]
        df = df[available_cols]
        df.index = pd.to_datetime(df.index)
        df.index.name = "date"
        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)
        return df

    # ─── Daily periods: use Parquet cache ───
    parquet_path = _parquet_path(ticker)
    fetch_period = "5y"

    if not force_refresh and _is_cache_fresh(parquet_path, max_age_hours=1):
        df = pd.read_parquet(parquet_path)
    else:
        yf_ticker = yf.Ticker(ticker)

        if start_date and end_date:
            df = yf_ticker.history(start=start_date, end=end_date, auto_adjust=True)
        else:
            df = yf_ticker.history(period=fetch_period, auto_adjust=True)

        if df.empty:
            raise ValueError(f"No data found for ticker: {ticker}")

        df.columns = [c.lower().replace(" ", "_") for c in df.columns]
        ohlcv_cols = ["open", "high", "low", "close", "volume"]
        available_cols = [c for c in ohlcv_cols if c in df.columns]
        df = df[available_cols]
        df.index = pd.to_datetime(df.index)
        df.index.name = "date"
        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)

        df.to_parquet(parquet_path, compression=settings.parquet_compression)

    # Apply date/period filtering on the cached/fetched data
    if start_date:
        df = df[df.index >= start_date]
    if end_date:
        df = df[df.index <= end_date]

    if not start_date and not end_date and period:
        cutoff = _period_to_cutoff(period)
        if cutoff is not None:
            df = df[df.index >= cutoff]

    return df


def _period_to_cutoff(period: str) -> datetime | None:
    """Convert a yfinance period string to a cutoff datetime."""
    now = datetime.now()
    period = period.lower().strip()
    if period == 'ytd':
        return datetime(now.year, 1, 1)
    elif period.endswith('y'):
        years = int(period[:-1])
        return now - timedelta(days=years * 365)
    elif period.endswith('mo'):
        months = int(period[:-2])
        return now - timedelta(days=months * 30)
    elif period.endswith('d'):
        days = int(period[:-1])
        return now - timedelta(days=days)
    elif period == 'max':
        return None
    return None


async def get_ticker_info(ticker: str) -> dict:
    """Get basic info about a ticker."""
    try:
        yf_ticker = yf.Ticker(ticker)
        info = yf_ticker.info
        return {
            "symbol": info.get("symbol", ticker),
            "name": info.get("shortName", info.get("longName", ticker)),
            "exchange": info.get("exchange", ""),
            "asset_type": info.get("quoteType", ""),
            "currency": info.get("currency", ""),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "market_cap": info.get("marketCap", None),
        }
    except Exception:
        return {"symbol": ticker, "name": ticker}


# ─────────────────────────────────────────────
# MISSING DATA & PREPROCESSING
# ─────────────────────────────────────────────

def handle_missing_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Handle missing data in OHLCV DataFrame.
    Returns (cleaned_df, report).
    """
    report = {
        "total_rows": int(len(df)),
        "columns": {},
    }

    for col in df.columns:
        missing_count = int(df[col].isna().sum())
        missing_pct = float((missing_count / len(df)) * 100) if len(df) > 0 else 0.0

        # Detect gaps (consecutive missing values)
        gaps = []
        if missing_count > 0:
            is_missing = df[col].isna()
            groups = (is_missing != is_missing.shift()).cumsum()
            for _, group in df[is_missing].groupby(groups[is_missing]):
                gaps.append({
                    "start": str(group.index[0].date()),
                    "end": str(group.index[-1].date()),
                    "length": int(len(group)),
                })

        report["columns"][col] = {
            "missing_count": missing_count,
            "missing_pct": round(float(missing_pct), 2),
            "gaps": gaps,
        }

    # Fill missing values: forward-fill then backward-fill
    cleaned = df.ffill().bfill()

    return cleaned, report


# ─────────────────────────────────────────────
# OUTLIER DETECTION
# ─────────────────────────────────────────────

def detect_outliers(
    df: pd.DataFrame,
    column: str = "close",
    method: str = "iqr",
) -> dict:
    """
    Detect outliers using IQR or Z-score method.
    """
    series = df[column].dropna()

    if method == "iqr":
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR
    elif method == "zscore":
        mean = series.mean()
        std = series.std()
        lower = mean - 3 * std
        upper = mean + 3 * std
    else:
        raise ValueError(f"Unknown method: {method}")

    outliers = series[(series < lower) | (series > upper)]

    return {
        "method": method,
        "column": column,
        "total_points": int(len(series)),
        "outlier_count": int(len(outliers)),
        "outlier_pct": round(float(len(outliers) / len(series)) * 100, 2),
        "outlier_dates": [str(d.date()) for d in outliers.index],
        "outlier_values": [round(float(v), 4) for v in outliers.values],
        "lower_bound": round(float(lower), 4),
        "upper_bound": round(float(upper), 4),
    }


def detect_all_outliers(df: pd.DataFrame) -> list[dict]:
    """Detect outliers across all numeric columns using both methods."""
    results = []
    for col in ["close", "volume"]:
        if col in df.columns:
            for method in ["iqr", "zscore"]:
                results.append(detect_outliers(df, column=col, method=method))
    return results


# ─────────────────────────────────────────────
# EDA COMPUTATIONS
# ─────────────────────────────────────────────

def compute_returns(df: pd.DataFrame) -> pd.Series:
    """Compute daily log returns from close prices."""
    return np.log(df["close"] / df["close"].shift(1)).dropna()


def compute_distribution_stats(df: pd.DataFrame) -> dict:
    """
    Compute distribution statistics for daily returns.
    """
    returns = compute_returns(df)

    # Histogram
    hist_counts, hist_bins = np.histogram(returns, bins=50)

    # Annualized metrics (252 trading days)
    ann_vol = float(returns.std() * np.sqrt(252))
    ann_ret = float(returns.mean() * 252)

    return {
        "mean": round(float(returns.mean()), 6),
        "std": round(float(returns.std()), 6),
        "skewness": round(float(returns.skew()), 4),
        "kurtosis": round(float(returns.kurtosis()), 4),
        "min_val": round(float(returns.min()), 6),
        "max_val": round(float(returns.max()), 6),
        "percentiles": {
            "1%": round(float(returns.quantile(0.01)), 6),
            "5%": round(float(returns.quantile(0.05)), 6),
            "25%": round(float(returns.quantile(0.25)), 6),
            "50%": round(float(returns.quantile(0.50)), 6),
            "75%": round(float(returns.quantile(0.75)), 6),
            "95%": round(float(returns.quantile(0.95)), 6),
            "99%": round(float(returns.quantile(0.99)), 6),
        },
        "histogram_bins": [round(float(b), 6) for b in hist_bins],
        "histogram_counts": [int(c) for c in hist_counts],
        "annualized_volatility": round(ann_vol, 4),
        "annualized_return": round(ann_ret, 4),
    }


def compute_rolling_stats(
    df: pd.DataFrame,
    window: int = 20,
) -> dict:
    """
    Compute rolling statistics on close prices.
    """
    close = df["close"]
    roll = close.rolling(window=window)

    dates = [str(d.date()) for d in df.index]

    return {
        "dates": dates,
        "rolling_mean": [
            round(float(v), 4) if pd.notna(v) else None
            for v in roll.mean()
        ],
        "rolling_std": [
            round(float(v), 4) if pd.notna(v) else None
            for v in roll.std()
        ],
        "rolling_min": [
            round(float(v), 4) if pd.notna(v) else None
            for v in roll.min()
        ],
        "rolling_max": [
            round(float(v), 4) if pd.notna(v) else None
            for v in roll.max()
        ],
        "window": window,
    }


def compute_volatility_clustering(
    df: pd.DataFrame,
    window: int = 20,
) -> dict:
    """
    Analyze volatility clustering using squared returns
    and Ljung-Box test.
    """
    returns = compute_returns(df)
    squared_returns = returns ** 2

    # Rolling volatility
    rolling_vol = returns.rolling(window=window).std() * np.sqrt(252)

    # Autocorrelation of squared returns (measure of clustering)
    autocorr = float(squared_returns.autocorr(lag=1))

    # Ljung-Box test for autocorrelation in squared returns
    lb_result = acorr_ljungbox(squared_returns.dropna(), lags=[10], return_df=True)
    lb_stat = float(lb_result["lb_stat"].iloc[0])
    lb_pvalue = float(lb_result["lb_pvalue"].iloc[0])

    dates = [str(d.date()) for d in returns.index]

    return {
        "dates": dates,
        "squared_returns": [round(float(v), 8) for v in squared_returns],
        "rolling_volatility": [
            round(float(v), 4) if pd.notna(v) else None
            for v in rolling_vol
        ],
        "autocorr_squared_returns": round(autocorr, 4),
        "ljung_box_stat": round(lb_stat, 4),
        "ljung_box_pvalue": round(lb_pvalue, 6),
        "is_clustered": lb_pvalue < 0.05,
    }


def compute_acf_pacf(
    df: pd.DataFrame,
    lags: int = 40,
) -> dict:
    """
    Compute ACF and PACF for daily returns.
    """
    returns = compute_returns(df).dropna()

    # Compute ACF and PACF
    acf_values = acf(returns, nlags=lags, fft=True)
    pacf_values = pacf(returns, nlags=lags, method="ywm")

    # Confidence interval (95%)
    n = len(returns)
    ci = 1.96 / np.sqrt(n)

    # Find significant lags
    sig_acf = [i for i in range(1, len(acf_values)) if abs(acf_values[i]) > ci]
    sig_pacf = [i for i in range(1, len(pacf_values)) if abs(pacf_values[i]) > ci]

    return {
        "lags": list(range(lags + 1)),
        "acf_values": [round(float(v), 6) for v in acf_values],
        "pacf_values": [round(float(v), 6) for v in pacf_values],
        "confidence_interval": round(float(ci), 6),
        "significant_acf_lags": sig_acf,
        "significant_pacf_lags": sig_pacf,
    }


# ─────────────────────────────────────────────
# DATA QUALITY REPORT
# ─────────────────────────────────────────────

def generate_quality_report(df: pd.DataFrame, ticker: str) -> dict:
    """
    Generate a comprehensive data quality report.
    """
    _, missing_report = handle_missing_data(df)
    outliers = detect_all_outliers(df)

    # Detect trading day gaps (gaps > 3 calendar days)
    trading_gaps = []
    if len(df) > 1:
        date_diffs = pd.Series(df.index).diff().dt.days
        for i, diff in enumerate(date_diffs):
            if pd.notna(diff) and diff > 4:  # > 4 calendar days = unusual gap
                trading_gaps.append({
                    "start": str(df.index[i - 1].date()),
                    "end": str(df.index[i].date()),
                    "calendar_days": int(diff),
                })

    # Compute quality score (0-100)
    total_missing = sum(
        c["missing_count"] for c in missing_report["columns"].values()
    )
    total_cells = len(df) * len(df.columns)
    completeness = ((total_cells - total_missing) / total_cells * 100) if total_cells > 0 else 100

    # Penalize for outliers and gaps
    outlier_penalty = min(len(outliers) * 2, 20)
    gap_penalty = min(len(trading_gaps) * 3, 15)
    quality_score = max(0, completeness - outlier_penalty - gap_penalty)

    return {
        "ticker": ticker,
        "total_rows": int(len(df)),
        "date_range": {
            "start": str(df.index[0].date()) if len(df) > 0 else "",
            "end": str(df.index[-1].date()) if len(df) > 0 else "",
        },
        "completeness_pct": round(float(completeness), 2),
        "missing_data": missing_report,
        "outliers": outliers,
        "trading_days_gaps": trading_gaps,
        "quality_score": round(float(quality_score), 2),
    }


# ─────────────────────────────────────────────
# COMBINED EDA
# ─────────────────────────────────────────────

async def compute_full_eda(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
    rolling_window: int = 20,
    acf_lags: int = 40,
) -> dict:
    """
    Run full EDA analysis on a ticker.
    Returns distribution stats, rolling stats, volatility clustering.
    """
    df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)

    # Handle missing data first
    df, _ = handle_missing_data(df)

    return {
        "ticker": ticker,
        "distribution": compute_distribution_stats(df),
        "rolling_stats": compute_rolling_stats(df, window=rolling_window),
        "volatility_clustering": compute_volatility_clustering(df, window=rolling_window),
    }
