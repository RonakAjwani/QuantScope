"""
ML backtest regression check.

⚠️  UNSTABLE: These tests compare live ML output against a fixed baseline.
They are inherently non-deterministic because:
    1. Market data changes daily (yfinance pulls fresh OHLCV).
    2. ML training (XGBoost) is stochastic — different random seeds yield
       different models even on identical data.
    3. The baseline was captured at a specific point in time and will drift.

These tests are excluded from the default test gate (pytest -m "not unstable").
Run them on-demand with:  pytest -m unstable -v

If they fail repeatedly, delete them rather than pretending they provide
true regression safety.  The strategy-template tests (test_strategies.py) are
the real deploy gate.
"""

import json
import asyncio
from pathlib import Path

import pytest

# Wide tolerance — live data drifts, ML is stochastic
TOLERANCE = 5.0
TRADE_COUNT_TOLERANCE_PCT = 0.20  # ±20%
BASELINE_PATH = Path(__file__).parent / "baseline_ml_backtest.json"

unstable = pytest.mark.unstable


@pytest.fixture(scope="module")
def baseline():
    if not BASELINE_PATH.exists():
        pytest.skip("baseline_ml_backtest.json not found — run _capture_baseline.py first")
    with open(BASELINE_PATH) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def current_result():
    from app.services.backtesting import run_full_backtest
    return asyncio.get_event_loop().run_until_complete(
        run_full_backtest("AAPL", model_type="xgboost", monte_carlo_perms=100)
    )


@unstable
class TestMLBacktestRegression:
    """Compare current ML backtest output against pre-Phase 1 baseline.

    These are marked @unstable and excluded from the deploy gate.
    """

    def test_total_return_within_tolerance(self, baseline, current_result):
        current = current_result["backtest"]["total_return_pct"]
        expected = baseline["backtest"]["total_return_pct"]
        assert abs(current - expected) <= TOLERANCE, (
            f"total_return_pct drifted: {current} vs baseline {expected} "
            f"(tolerance={TOLERANCE})"
        )

    def test_sharpe_within_tolerance(self, baseline, current_result):
        current = current_result["backtest"]["sharpe_ratio"]
        expected = baseline["backtest"]["sharpe_ratio"]
        assert abs(current - expected) <= TOLERANCE, (
            f"sharpe_ratio drifted: {current} vs baseline {expected}"
        )

    def test_max_drawdown_within_tolerance(self, baseline, current_result):
        current = current_result["backtest"]["max_drawdown_pct"]
        expected = baseline["backtest"]["max_drawdown_pct"]
        assert abs(current - expected) <= TOLERANCE, (
            f"max_drawdown_pct drifted: {current} vs baseline {expected}"
        )

    def test_total_trades_range(self, baseline, current_result):
        current = current_result["backtest"]["total_trades"]
        expected = baseline["backtest"]["total_trades"]
        lo = int(expected * (1 - TRADE_COUNT_TOLERANCE_PCT))
        hi = int(expected * (1 + TRADE_COUNT_TOLERANCE_PCT))
        assert lo <= current <= hi, (
            f"total_trades out of range: {current} not in [{lo}, {hi}] "
            f"(baseline={expected}, tolerance=±{TRADE_COUNT_TOLERANCE_PCT*100}%)"
        )
