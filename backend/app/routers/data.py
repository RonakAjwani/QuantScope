"""
QuantScope — Data Pipeline API Router
Endpoints for ticker search, data fetching, EDA, and quality reports.
"""

import math

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional

from app.models.schemas import (
    FetchRequest,
    EDARequest,
)
from app.services.data_pipeline import (
    search_ticker,
    fetch_ohlcv,
    get_ticker_info,
    handle_missing_data,
    compute_distribution_stats,
    compute_rolling_stats,
    compute_volatility_clustering,
    compute_acf_pacf,
    detect_all_outliers,
    generate_quality_report,
    compute_full_eda,
)
from app.services.exchange_info import get_market_status

router = APIRouter()


@router.get("/market-info/{ticker}")
async def market_info(ticker: str):
    """Get exchange and market status for a ticker."""
    try:
        return get_market_status(ticker)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _safe_float(v, decimals: int = 4):
    """Convert a value to a JSON-safe float (NaN/Inf → None)."""
    f = float(v)
    if math.isnan(f) or math.isinf(f):
        return None
    return round(f, decimals)


# ─────────────────────────────────────────────
# TICKER SEARCH
# ─────────────────────────────────────────────

@router.get("/search")
async def api_search_ticker(q: str = Query(..., min_length=1, description="Search query")):
    """Search for tickers matching a query string."""
    try:
        results = await search_ticker(q)
        return {"query": q, "results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/info/{ticker}")
async def api_ticker_info(ticker: str):
    """Get detailed information about a specific ticker."""
    try:
        info = await get_ticker_info(ticker)
        return info
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Ticker info not found: {str(e)}")


# ─────────────────────────────────────────────
# DATA FETCHING
# ─────────────────────────────────────────────

@router.post("/fetch")
async def api_fetch_data(request: FetchRequest):
    """Fetch & cache OHLCV data for a ticker."""
    try:
        df = await fetch_ohlcv(
            ticker=request.ticker,
            start_date=request.start_date,
            end_date=request.end_date,
            period=request.period,
        )
        df = df.dropna(subset=["close"])

        return {
            "ticker": request.ticker,
            "total_rows": len(df),
            "date_range": {
                "start": str(df.index[0].date()),
                "end": str(df.index[-1].date()),
            },
            "columns": list(df.columns),
            "dates": [str(d.date()) for d in df.index],
            "open": [_safe_float(v) for v in df["open"]],
            "high": [_safe_float(v) for v in df["high"]],
            "low": [_safe_float(v) for v in df["low"]],
            "close": [_safe_float(v) for v in df["close"]],
            "volume": [_safe_float(v, 2) for v in df["volume"]],
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")


@router.get("/ohlcv/{ticker}")
async def api_get_ohlcv(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: Optional[str] = "5y",
):
    """Get OHLCV data (fetches if not cached). Returns timestamps for intraday."""
    try:
        df = await fetch_ohlcv(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            period=period,
        )
        df = df.dropna(subset=["close"])

        # For intraday periods (1d, 5d), preserve the full datetime including time
        # For daily periods, return date-only strings
        is_intraday = period and period.lower() in ('1d', '5d')
        if is_intraday:
            dates = [d.strftime('%Y-%m-%dT%H:%M:%S') for d in df.index]
        else:
            dates = [str(d.date()) for d in df.index]

        # Cache-Control: intraday data changes fast (60s), daily data is stable (300s)
        max_age = 60 if is_intraday else 300
        response_data = {
            "ticker": ticker,
            "period": period,
            "is_intraday": bool(is_intraday),
            "total_rows": len(df),
            "date_range": {
                "start": str(df.index[0].date()),
                "end": str(df.index[-1].date()),
            },
            "dates": dates,
            "open": [_safe_float(v) for v in df["open"]],
            "high": [_safe_float(v) for v in df["high"]],
            "low": [_safe_float(v) for v in df["low"]],
            "close": [_safe_float(v) for v in df["close"]],
            "volume": [_safe_float(v, 2) for v in df["volume"]],
        }
        return JSONResponse(
            content=response_data,
            headers={"Cache-Control": f"public, max-age={max_age}"},
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get data: {str(e)}")


# ─────────────────────────────────────────────
# EDA ENDPOINTS
# ─────────────────────────────────────────────

@router.get("/eda/{ticker}")
async def api_eda(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    rolling_window: int = Query(default=20, ge=5, le=252),
    acf_lags: int = Query(default=40, ge=5, le=100),
):
    """
    Get full EDA analysis: distribution stats, rolling stats,
    volatility clustering.
    """
    try:
        result = await compute_full_eda(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            rolling_window=rolling_window,
            acf_lags=acf_lags,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"EDA computation failed: {str(e)}")


@router.get("/acf/{ticker}")
async def api_acf_pacf(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    lags: int = Query(default=40, ge=5, le=100),
):
    """Get ACF and PACF analysis for daily returns."""
    try:
        df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
        df, _ = handle_missing_data(df)
        result = compute_acf_pacf(df, lags=lags)
        return {"ticker": ticker, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ACF/PACF failed: {str(e)}")


@router.get("/distribution/{ticker}")
async def api_distribution(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Get return distribution statistics."""
    try:
        df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
        df, _ = handle_missing_data(df)
        result = compute_distribution_stats(df)
        return {"ticker": ticker, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Distribution analysis failed: {str(e)}")


# ─────────────────────────────────────────────
# DATA QUALITY
# ─────────────────────────────────────────────

@router.get("/quality/{ticker}")
async def api_quality_report(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Get comprehensive data quality report."""
    try:
        df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
        report = generate_quality_report(df, ticker)
        return report
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quality report failed: {str(e)}")


@router.get("/outliers/{ticker}")
async def api_outliers(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Detect outliers in OHLCV data."""
    try:
        df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
        df, _ = handle_missing_data(df)
        outliers = detect_all_outliers(df)
        return {"ticker": ticker, "outliers": outliers}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Outlier detection failed: {str(e)}")
