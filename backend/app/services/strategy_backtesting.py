"""
QuantScope — Strategy Backtesting Pipeline

Wires rule-based strategy templates into the existing ``run_backtest()``
engine, adding transaction-cost modelling, sub-period (yearly) breakdown,
parameter-sensitivity grid, and currency-aware cost explanations.

This module is completely separate from the ML backtest pipeline in
``backtesting.py``.  It does NOT modify ``run_backtest()`` or
``run_full_backtest()`` in any way.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime

import numpy as np
import pandas as pd
import yfinance as yf

from app.services.backtesting import run_backtest
from app.services.feature_engineering import (
    generate_features_for_ticker,
    generate_all_features,
)
from app.services.data_pipeline import fetch_ohlcv, handle_missing_data
from app.strategies.registry import get_strategy

logger = logging.getLogger(__name__)


def _sanitize(obj: object) -> object:
    """Recursively convert numpy types to native Python types for JSON serialization."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return [_sanitize(v) for v in obj.tolist()]
    return obj


# ──────────────────────────────────────────────
# CURRENCY HELPERS
# ──────────────────────────────────────────────

CURRENCY_SYMBOLS: dict[str, str] = {
    "INR": "\u20b9", "USD": "$", "EUR": "\u20ac", "GBP": "\u00a3",
    "JPY": "\u00a5", "CNY": "\u00a5", "KRW": "\u20a9", "HKD": "HK$",
    "SGD": "S$", "AUD": "A$", "CAD": "C$", "BRL": "R$",
    "GBp": "\u00a3",  # LSE pence
}

EXAMPLE_TRADE_SIZES: dict[str, int] = {
    "INR": 100_000, "USD": 10_000, "EUR": 10_000, "GBP": 10_000,
    "JPY": 1_000_000, "CNY": 100_000, "KRW": 10_000_000,
    "HKD": 100_000, "SGD": 10_000, "AUD": 10_000, "CAD": 10_000,
    "BRL": 50_000, "GBp": 10_000,
}

COST_DRAG_WARNING_THRESHOLD = 0.30  # 30 %


def _format_number(value: int | float, currency: str) -> str:
    """Locale-aware number formatting (Indian commas for INR)."""
    if currency == "INR":
        s = str(int(value))
        # Indian grouping: last 3 digits, then pairs of 2
        if len(s) <= 3:
            return s
        result = s[-3:]
        remaining = s[:-3]
        while remaining:
            result = remaining[-2:] + "," + result
            remaining = remaining[:-2]
        return result
    return f"{value:,.0f}"


def get_cost_explanation(ticker: str, cost_pct: float) -> str:
    """
    Return a human-readable note explaining what ``cost_pct`` means
    in the ticker's native currency.
    """
    try:
        info = yf.Ticker(ticker).info
        currency = info.get("currency", "USD")
    except Exception:
        currency = "USD"

    sym = CURRENCY_SYMBOLS.get(currency, currency)
    trade_size = EXAMPLE_TRADE_SIZES.get(currency, 10_000)
    cost_per_leg = trade_size * (cost_pct / 100)

    size_str = _format_number(trade_size, currency)
    cost_str = _format_number(cost_per_leg, currency)

    return (
        f"At {sym}{size_str} per trade, this is "
        f"{sym}{cost_str} per entry and {sym}{cost_str} per exit."
    )


# ──────────────────────────────────────────────
# TRANSACTION COST MODEL
# ──────────────────────────────────────────────

def apply_transaction_costs(
    backtest_result: dict,
    signals: np.ndarray,
    cost_pct: float,
) -> dict:
    """
    Overlay transaction costs on an existing backtest result.

    Counts position changes (flat→long and long→flat) and deducts
    ``cost_pct``% of equity at each trade.

    Returns the original result dict with extra ``cost_analysis`` key.
    """
    equity = np.array(backtest_result["equity_curve"]["strategy"], dtype=float)
    n = min(len(equity) - 1, len(signals))  # equity has n+1 points

    # Detect position changes (entry = 1→2, exit = 2→1)
    trade_indices: list[int] = []
    for i in range(1, n):
        if signals[i] != signals[i - 1]:
            trade_indices.append(i)

    total_cost = 0.0
    adjusted_equity = equity.copy()
    cost_fraction = cost_pct / 100

    for idx in trade_indices:
        cost = adjusted_equity[idx] * cost_fraction
        total_cost += cost
        # Apply cost to this point and all subsequent points
        adjusted_equity[idx:] -= cost

    gross_return = backtest_result["total_return_pct"]
    net_equity_return = (
        (adjusted_equity[-1] / adjusted_equity[0] - 1) * 100
        if adjusted_equity[0] != 0 else 0
    )

    total_cost_drag = gross_return - net_equity_return if gross_return != 0 else 0
    cost_drag_pct = (
        abs(total_cost_drag / gross_return) if gross_return != 0 else 0
    )

    return {
        "gross_return_pct": round(float(gross_return), 2),
        "net_return_pct": round(float(net_equity_return), 2),
        "total_cost": round(float(total_cost), 2),
        "total_cost_drag_pct": round(float(cost_drag_pct * 100), 2),
        "cost_warning": bool(cost_drag_pct > COST_DRAG_WARNING_THRESHOLD),
        "trade_count": len(trade_indices),
        "adjusted_equity": [round(float(v), 2) for v in adjusted_equity],
    }


# ──────────────────────────────────────────────
# SUB-PERIOD BREAKDOWN
# ──────────────────────────────────────────────

def compute_sub_period_breakdown(
    equity_values: list[float],
    dates: list[str],
) -> list[dict]:
    """
    Break the equity curve into calendar years and compute
    per-year return, max drawdown, and trade count.
    """
    if not equity_values or not dates:
        return []

    # Build a date→equity series
    yearly: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for i, ds in enumerate(dates):
        try:
            year = int(ds[:4])
        except (ValueError, IndexError):
            continue
        if i < len(equity_values):
            yearly[year].append((i, equity_values[i]))

    result = []
    for year in sorted(yearly.keys()):
        points = yearly[year]
        if len(points) < 2:
            continue
        start_val = points[0][1]
        end_val = points[-1][1]
        ret_pct = ((end_val / start_val) - 1) * 100 if start_val else 0

        # Max drawdown within year
        vals = np.array([p[1] for p in points])
        peak = np.maximum.accumulate(vals)
        dd = (vals - peak) / np.where(peak != 0, peak, 1)
        max_dd = float(np.min(dd)) * 100

        result.append({
            "year": year,
            "return_pct": round(float(ret_pct), 2),
            "max_drawdown_pct": round(float(max_dd), 2),
            "data_points": len(points),
        })

    return result


# ──────────────────────────────────────────────
# MAIN PIPELINE
# ──────────────────────────────────────────────

async def run_strategy_backtest(
    ticker: str,
    template_id: str,
    preset_id: str,
    params: dict | None = None,
    cost_pct: float = 0.1,
    initial_capital: float = 100_000.0,
) -> dict:
    """
    Full pipeline: data → features → strategy signals → backtest →
    transaction costs → sub-period breakdown.
    """
    # 1–2. Fetch data and generate all technical features
    features_df = await generate_features_for_ticker(ticker)

    # 3. Get strategy and generate signals
    strategy = get_strategy(template_id)
    preset = strategy.get_preset(preset_id)
    effective_params = {**preset.default_params, **(params or {})}
    signals = strategy.generate_signals(features_df, preset_id, effective_params)

    # 4. Prepare arrays for the existing run_backtest()
    prices = features_df["close"].values
    dates = [str(d.date()) for d in features_df.index]

    # 5. Run the core backtest (untouched, reused as-is)
    backtest_result = run_backtest(
        prices=prices,
        signals=signals,
        dates=dates,
        initial_capital=initial_capital,
    )

    # 6. Apply transaction costs
    cost_analysis = apply_transaction_costs(backtest_result, signals, cost_pct)

    # 7. Sub-period breakdown
    equity_dates = backtest_result["equity_curve"]["dates"]
    equity_values = backtest_result["equity_curve"]["strategy"]
    sub_period = compute_sub_period_breakdown(equity_values, equity_dates)

    # 8. Cost explanation
    cost_explanation = get_cost_explanation(ticker, cost_pct)

    # 9. Additional metrics
    strategy_returns = []
    for i in range(1, len(equity_values)):
        if equity_values[i - 1] != 0:
            strategy_returns.append(
                (equity_values[i] / equity_values[i - 1]) - 1
            )
    strategy_returns = np.array(strategy_returns)
    active_returns = strategy_returns[strategy_returns != 0]

    # Calmar ratio: annualised return / abs(max drawdown)
    total_days = len(equity_values) - 1
    ann_return = (
        ((equity_values[-1] / equity_values[0]) ** (252 / total_days) - 1) * 100
        if total_days > 0 and equity_values[0] > 0 else 0
    )
    max_dd_abs = abs(backtest_result["max_drawdown_pct"])
    calmar = round(float(ann_return / max_dd_abs), 4) if max_dd_abs > 0 else 0

    # Profit factor
    wins = active_returns[active_returns > 0]
    losses = active_returns[active_returns < 0]
    profit_factor = (
        round(float(np.sum(wins) / abs(np.sum(losses))), 4)
        if len(losses) > 0 and np.sum(losses) != 0 else 0
    )

    # Avg win / avg loss
    avg_win = round(float(np.mean(wins) * 100), 4) if len(wins) > 0 else 0
    avg_loss = round(float(np.mean(losses) * 100), 4) if len(losses) > 0 else 0

    return _sanitize({
        "ticker": ticker,
        "strategy_info": {
            "template_id": template_id,
            "template_name": strategy.name,
            "preset_id": preset_id,
            "preset_label": preset.label,
            "params": effective_params,
            "position_type": strategy.position_type,
        },
        "backtest": backtest_result,
        "metrics": {
            "total_return_pct": backtest_result["total_return_pct"],
            "excess_return_pct": backtest_result["excess_return_pct"],
            "sharpe_ratio": backtest_result["sharpe_ratio"],
            "max_drawdown_pct": backtest_result["max_drawdown_pct"],
            "calmar_ratio": calmar,
            "win_rate_pct": backtest_result["win_rate_pct"],
            "total_trades": backtest_result["total_trades"],
            "profit_factor": profit_factor,
            "avg_win_pct": avg_win,
            "avg_loss_pct": avg_loss,
            "annualized_return_pct": round(float(ann_return), 2),
        },
        "cost_analysis": {
            **cost_analysis,
            "cost_pct": cost_pct,
            "cost_explanation": cost_explanation,
        },
        "sub_period": sub_period,
        "signals": {
            "dates": dates,
            "values": [int(s) for s in signals],
        },
    })


# ──────────────────────────────────────────────
# PARAMETER SENSITIVITY GRID
# ──────────────────────────────────────────────

async def run_sensitivity_grid(
    ticker: str,
    template_id: str,
    preset_id: str,
    cost_pct: float = 0.1,
    initial_capital: float = 100_000.0,
) -> dict:
    """
    Run the strategy backtest across the preset's parameter grid.

    Always operates within a single preset — never mixes presets.
    Capped at 9 combinations.
    """
    strategy = get_strategy(template_id)
    grid = strategy.get_parameter_grid(preset_id)

    # Enforce cap
    grid = grid[:9]

    # Pre-fetch data once (avoid redundant yfinance calls)
    df = await fetch_ohlcv(ticker)
    df, _ = handle_missing_data(df)
    features_df = generate_all_features(df)

    prices = features_df["close"].values
    dates = [str(d.date()) for d in features_df.index]

    results: list[dict] = []
    for combo in grid:
        try:
            signals = strategy.generate_signals(features_df, preset_id, combo)
            bt = run_backtest(prices, signals, dates, initial_capital)

            # Quick cost drag check
            cost_info = apply_transaction_costs(bt, signals, cost_pct)

            results.append({
                "params": combo,
                "total_return_pct": bt["total_return_pct"],
                "net_return_pct": cost_info["net_return_pct"],
                "sharpe_ratio": bt["sharpe_ratio"],
                "max_drawdown_pct": bt["max_drawdown_pct"],
                "total_trades": bt["total_trades"],
                "cost_warning": cost_info["cost_warning"],
            })
        except Exception as e:
            logger.warning(f"Sensitivity combo {combo} failed: {e}")
            results.append({
                "params": combo,
                "error": str(e),
            })

    return _sanitize({
        "ticker": ticker,
        "template_id": template_id,
        "preset_id": preset_id,
        "grid_size": len(results),
        "results": results,
    })
