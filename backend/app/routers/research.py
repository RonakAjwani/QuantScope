"""
QuantScope — Research Workspace API Router

Endpoints for rule-based strategy backtesting, parameter sensitivity,
peer comparison, and transaction cost information.  Registered at
``/api/research`` in main.py.
"""

import logging
import traceback

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.strategies.registry import list_strategies, get_strategy
from app.services.strategy_backtesting import (
    run_strategy_backtest,
    run_sensitivity_grid,
    get_cost_explanation,
)
from app.services.peer_comparison import resolve_peers
from app.limiter import limiter

logger = logging.getLogger(__name__)
router = APIRouter()


# ──────────────────────────────────────────────
# REQUEST SCHEMAS
# ──────────────────────────────────────────────

class StrategyBacktestRequest(BaseModel):
    ticker: str
    template_id: str
    preset_id: str
    params: dict = {}
    cost_pct: float = Field(default=0.1, ge=0, le=5.0)
    initial_capital: float = Field(default=100000.0, ge=1000)


class SensitivityRequest(BaseModel):
    ticker: str
    template_id: str
    preset_id: str  # grid runs within THIS preset only
    cost_pct: float = Field(default=0.1, ge=0, le=5.0)
    initial_capital: float = Field(default=100000.0, ge=1000)


# ──────────────────────────────────────────────
# ENDPOINTS
# ──────────────────────────────────────────────

@router.get("/templates")
async def api_list_templates():
    """List all available strategy templates with presets and parameter schemas."""
    try:
        return {"templates": list_strategies()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backtest")
@limiter.limit("30/minute")
async def api_run_strategy_backtest(request: Request, body: StrategyBacktestRequest):
    """
    Run a single strategy backtest for a ticker + template + preset.

    Returns backtest results, metrics, cost analysis, sub-period breakdown,
    and strategy signal overlay data.
    """
    try:
        result = await run_strategy_backtest(
            ticker=body.ticker,
            template_id=body.template_id,
            preset_id=body.preset_id,
            params=body.params or None,
            cost_pct=body.cost_pct,
            initial_capital=body.initial_capital,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Strategy backtest failed for %s: %s", body.ticker, e)
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Strategy backtest failed: {str(e)}",
        )


@router.post("/sensitivity")
@limiter.limit("30/minute")
async def api_run_sensitivity_grid(request: Request, body: SensitivityRequest):
    """
    Run parameter sensitivity grid within the specified preset.

    Capped at 9 combinations (3x3).  Runs asynchronously without
    blocking the main backtest result.
    """
    try:
        result = await run_sensitivity_grid(
            ticker=body.ticker,
            template_id=body.template_id,
            preset_id=body.preset_id,
            cost_pct=body.cost_pct,
            initial_capital=body.initial_capital,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Sensitivity grid failed for %s: %s", body.ticker, e)
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Sensitivity grid failed: {str(e)}",
        )


@router.get("/peers/{ticker}")
async def api_resolve_peers(ticker: str):
    """
    Resolve sector peers for a ticker.

    Returns same-exchange sector peers, global comparables, and an
    Indian sectoral index benchmark (if applicable).  Analyst rating
    may be null — that is expected and should NOT be treated as an error.
    """
    try:
        result = await resolve_peers(ticker)
        return result
    except Exception as e:
        logger.error("Peer resolution failed for %s: %s", ticker, e)
        raise HTTPException(
            status_code=500,
            detail=f"Peer resolution failed: {str(e)}",
        )


@router.get("/cost-info/{ticker}")
async def api_cost_info(ticker: str, cost_pct: float = 0.1):
    """
    Get a currency-aware transaction cost explanation for the ticker.
    """
    try:
        explanation = get_cost_explanation(ticker, cost_pct)
        return {"ticker": ticker, "cost_pct": cost_pct, "explanation": explanation}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
