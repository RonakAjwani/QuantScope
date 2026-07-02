"""
QuantScope — Backtesting API Router
Endpoints for running backtests and Monte Carlo statistical tests.
"""

import traceback
import logging

from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from pydantic import BaseModel, Field

from app.services.backtesting import run_full_backtest
from app.limiter import limiter

logger = logging.getLogger(__name__)


router = APIRouter()


class BacktestRequest(BaseModel):
    ticker: str
    model_type: str = Field(default="xgboost", pattern="^(logistic|xgboost|lightgbm)$")
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    forward_days: int = Field(default=5, ge=1, le=30)
    buy_threshold: float = Field(default=0.01)
    sell_threshold: float = Field(default=-0.01)
    train_ratio: float = Field(default=0.7, ge=0.5, le=0.9)
    initial_capital: float = Field(default=100000.0, ge=1000.0)
    monte_carlo_perms: int = Field(default=500, ge=100, le=5000)


@router.post("/run")
@limiter.limit("30/minute")
async def api_run_backtest(request: Request, body: BacktestRequest):
    """Run a full backtest with Monte Carlo permutation test."""
    try:
        result = await run_full_backtest(
            ticker=body.ticker,
            model_type=body.model_type,
            start_date=body.start_date,
            end_date=body.end_date,
            forward_days=body.forward_days,
            buy_threshold=body.buy_threshold,
            sell_threshold=body.sell_threshold,
            train_ratio=body.train_ratio,
            initial_capital=body.initial_capital,
            monte_carlo_perms=body.monte_carlo_perms,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Backtest failed for {body.ticker}: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Backtest failed: {str(e)}")

