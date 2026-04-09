"""
QuantScope — Statistical Backtesting Engine
Walk-forward backtesting, Monte Carlo permutation testing, equity curves, and trade logs.
"""

import numpy as np
import pandas as pd
from typing import Optional

from app.services.data_pipeline import fetch_ohlcv, handle_missing_data
from app.services.feature_engineering import generate_features_for_ticker, get_feature_columns
from app.services.ml_signals import create_signal_target, _get_model, walk_forward_split
from app.config import settings


# ─────────────────────────────────────────────
# BACKTEST ENGINE
# ─────────────────────────────────────────────

def run_backtest(
    prices: np.ndarray,
    signals: np.ndarray,
    dates: list[str],
    initial_capital: float = 100000.0,
    position_size: float = 1.0,
) -> dict:
    """
    Run backtest on signal predictions.
    Signals: 0=sell, 1=hold, 2=buy
    """
    n = min(len(prices), len(signals))
    prices = prices[:n]
    signals = signals[:n]
    dates = dates[:n]

    # Compute daily returns
    daily_returns = np.diff(prices) / prices[:-1]

    # Signal-aligned returns (shift signals by 1 to avoid lookahead)
    strategy_returns = np.zeros(len(daily_returns))
    positions = np.zeros(len(daily_returns))

    for i in range(len(daily_returns)):
        if i == 0:
            continue
        signal = signals[i - 1]  # Use previous day's signal
        if signal == 2:  # Buy
            positions[i] = position_size
            strategy_returns[i] = daily_returns[i] * position_size
        elif signal == 0:  # Sell (short)
            positions[i] = -position_size
            strategy_returns[i] = -daily_returns[i] * position_size
        else:  # Hold
            positions[i] = 0
            strategy_returns[i] = 0

    # Equity curve
    equity = [initial_capital]
    for r in strategy_returns:
        equity.append(equity[-1] * (1 + r))
    equity = np.array(equity)

    # Buy & hold benchmark
    benchmark_returns = np.concatenate([[0], daily_returns])
    benchmark_equity = [initial_capital]
    for r in benchmark_returns:
        benchmark_equity.append(benchmark_equity[-1] * (1 + r))
    benchmark_equity = np.array(benchmark_equity)

    # Performance metrics
    total_return = (equity[-1] / initial_capital - 1) * 100
    benchmark_return = (benchmark_equity[-1] / initial_capital - 1) * 100

    # Sharpe Ratio (annualized)
    excess = strategy_returns
    sharpe = float(np.mean(excess) / np.std(excess) * np.sqrt(252)) if np.std(excess) > 0 else 0

    # Max Drawdown
    peak = np.maximum.accumulate(equity)
    drawdown = (equity - peak) / peak
    max_drawdown = float(np.min(drawdown)) * 100

    # Win rate
    winning_trades = np.sum(strategy_returns[strategy_returns > 0])
    losing_trades = abs(np.sum(strategy_returns[strategy_returns < 0]))
    n_trades = int(np.sum(strategy_returns != 0))
    win_rate = float(np.mean(strategy_returns[strategy_returns != 0] > 0) * 100) if n_trades > 0 else 0

    # Trade log
    trade_log = _generate_trade_log(signals, prices, dates)

    return {
        "initial_capital": initial_capital,
        "final_equity": round(float(equity[-1]), 2),
        "total_return_pct": round(float(total_return), 2),
        "benchmark_return_pct": round(float(benchmark_return), 2),
        "excess_return_pct": round(float(total_return - benchmark_return), 2),
        "sharpe_ratio": round(sharpe, 4),
        "max_drawdown_pct": round(float(max_drawdown), 2),
        "win_rate_pct": round(win_rate, 2),
        "total_trades": n_trades,
        "equity_curve": {
            "dates": dates + [dates[-1]],
            "strategy": [round(float(v), 2) for v in equity],
            "benchmark": [round(float(v), 2) for v in benchmark_equity],
        },
        "drawdown": {
            "dates": dates + [dates[-1]],
            "values": [round(float(v) * 100, 2) for v in drawdown],
        },
        "trade_log": trade_log,
    }


def _generate_trade_log(
    signals: np.ndarray,
    prices: np.ndarray,
    dates: list[str],
) -> list[dict]:
    """Generate a log of individual trades."""
    trades = []
    position = None
    entry_date = None
    entry_price = None

    for i in range(1, len(signals)):
        current_signal = int(signals[i])
        prev_signal = int(signals[i - 1])

        # Position change detected
        if current_signal != prev_signal:
            # Close previous position
            if position is not None:
                pnl = (prices[i] - entry_price) * (1 if position == "long" else -1)
                pnl_pct = (pnl / entry_price) * 100
                trades.append({
                    "entry_date": entry_date,
                    "exit_date": dates[i],
                    "position": position,
                    "entry_price": round(float(entry_price), 4),
                    "exit_price": round(float(prices[i]), 4),
                    "pnl": round(float(pnl), 4),
                    "pnl_pct": round(float(pnl_pct), 2),
                    "holding_days": i - int(dates.index(entry_date)) if entry_date in dates else 0,
                })
                position = None

            # Open new position
            if current_signal == 2:  # Buy
                position = "long"
                entry_date = dates[i]
                entry_price = prices[i]
            elif current_signal == 0:  # Sell
                position = "short"
                entry_date = dates[i]
                entry_price = prices[i]

    return trades


# ─────────────────────────────────────────────
# MONTE CARLO PERMUTATION TEST
# ─────────────────────────────────────────────

def monte_carlo_test(
    prices: np.ndarray,
    signals: np.ndarray,
    n_permutations: int = 1000,
    initial_capital: float = 100000.0,
) -> dict:
    """
    Monte Carlo permutation test: shuffle signals, compute null distribution
    of returns, compute p-value.
    """
    # Actual strategy return
    actual_result = run_backtest(prices, signals, [str(i) for i in range(len(prices))], initial_capital)
    actual_return = actual_result["total_return_pct"]

    # Permutation distribution
    null_returns = []
    for _ in range(n_permutations):
        shuffled = signals.copy()
        np.random.shuffle(shuffled)
        perm_result = run_backtest(prices, shuffled, [str(i) for i in range(len(prices))], initial_capital)
        null_returns.append(perm_result["total_return_pct"])

    null_returns = np.array(null_returns)

    # P-value: proportion of random strategies that beat actual
    p_value = float(np.mean(null_returns >= actual_return))

    # Histogram bins
    hist_counts, hist_bins = np.histogram(null_returns, bins=50)

    return {
        "actual_return_pct": round(float(actual_return), 2),
        "mean_null_return_pct": round(float(null_returns.mean()), 2),
        "std_null_return_pct": round(float(null_returns.std()), 2),
        "p_value": round(p_value, 4),
        "is_significant": p_value < 0.05,
        "n_permutations": n_permutations,
        "percentile": round(float(np.percentile(null_returns, [5, 25, 50, 75, 95]).tolist()[2]), 2),
        "histogram": {
            "bins": [round(float(b), 2) for b in hist_bins],
            "counts": [int(c) for c in hist_counts],
        },
    }


# ─────────────────────────────────────────────
# FULL BACKTEST PIPELINE
# ─────────────────────────────────────────────

async def run_full_backtest(
    ticker: str,
    model_type: str = "xgboost",
    start_date: str | None = None,
    end_date: str | None = None,
    forward_days: int = 5,
    buy_threshold: float = 0.01,
    sell_threshold: float = -0.01,
    train_ratio: float = 0.7,
    initial_capital: float = 100000.0,
    monte_carlo_perms: int = 500,
) -> dict:
    """
    Full backtest pipeline:
    1. Generate features
    2. Create signal target
    3. Train model (walk-forward)
    4. Generate predictions
    5. Run backtest
    6. Monte Carlo test
    """
    # 1. Generate features
    df = await generate_features_for_ticker(ticker, start_date, end_date)
    feature_cols = get_feature_columns(df)

    # 2. Create target
    target = create_signal_target(df, forward_days, buy_threshold, sell_threshold)

    # 3. Prepare data
    combined = df[feature_cols].copy()
    combined["target"] = target
    combined["close_price"] = df["close"]
    combined = combined.dropna()

    if len(combined) < 100:
        raise ValueError(f"Not enough data: {len(combined)} rows (need >= 100)")

    X = combined[feature_cols].values
    y = combined["target"].values.astype(int)
    prices = combined["close_price"].values
    dates = [str(d.date()) for d in combined.index]

    # 4. Walk-forward split & train
    X_train, X_test, y_train, y_test = walk_forward_split(X, y, train_ratio)
    split_idx = int(len(X) * train_ratio)

    model = _get_model(model_type)
    model.fit(X_train, y_train, feature_names=feature_cols)

    # 5. Generate predictions on test set
    test_predictions = model.predict(X_test)
    test_prices = prices[split_idx:]
    test_dates = dates[split_idx:]

    # 6. Run backtest
    backtest_result = run_backtest(
        test_prices, test_predictions, test_dates, initial_capital
    )

    # 7. Monte Carlo test (fewer perms for speed)
    mc_result = monte_carlo_test(
        test_prices, test_predictions, n_permutations=monte_carlo_perms, initial_capital=initial_capital
    )

    return {
        "ticker": ticker,
        "model_type": model.model_name,
        "config": {
            "forward_days": forward_days,
            "buy_threshold": buy_threshold,
            "sell_threshold": sell_threshold,
            "train_ratio": train_ratio,
            "initial_capital": initial_capital,
        },
        "data_summary": {
            "total_rows": int(len(combined)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
        },
        "backtest": backtest_result,
        "monte_carlo": mc_result,
    }
