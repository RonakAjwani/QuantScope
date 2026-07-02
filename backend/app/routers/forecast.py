"""
QuantScope — Forecasting API Router
Endpoints for time series forecasting, decomposition, and metrics.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from typing import Optional
from pydantic import BaseModel, Field

from app.services.forecasting import run_forecast, run_decomposition
from app.limiter import limiter


router = APIRouter()


class ForecastRequest(BaseModel):
    ticker: str
    model_type: str = Field(default="prophet", pattern="^(prophet|sarima)$")
    horizon: int = Field(default=30, ge=5, le=365)
    start_date: Optional[str] = None
    end_date: Optional[str] = None


@router.post("/run")
@limiter.limit("30/minute")
async def api_run_forecast(request: Request, body: ForecastRequest):
    """Run a forecast with the selected model."""
    try:
        result = await run_forecast(
            ticker=body.ticker,
            model_type=body.model_type,
            horizon=body.horizon,
            start_date=body.start_date,
            end_date=body.end_date,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecast failed: {str(e)}")


@router.get("/decomposition/{ticker}")
@limiter.limit("60/minute")
async def api_decomposition(
    request: Request,
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: int = Query(default=21, ge=5, le=252),
):
    """Get STL decomposition (trend, seasonal, residual)."""
    try:
        result = await run_decomposition(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            period=period,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Decomposition failed: {str(e)}")
