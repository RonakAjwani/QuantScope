"""
QuantScope — ML Signal Generation Service
Orchestrates model training, prediction, and evaluation for Buy/Hold/Sell signals.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import TimeSeriesSplit

from app.ml.logistic import LogisticSignalModel
from app.ml.xgboost_model import XGBoostSignalModel
from app.ml.isolation_forest import AnomalyDetector

try:
    from app.ml.lstm_model import LSTMSignalModel
    _HAS_LSTM = True
except ImportError:
    _HAS_LSTM = False
from app.services.feature_engineering import (
    generate_features_for_ticker,
    get_feature_columns,
)
from app.config import settings


# ─────────────────────────────────────────────
# TARGET ENGINEERING
# ─────────────────────────────────────────────

def create_signal_target(
    df: pd.DataFrame,
    forward_days: int = 5,
    buy_threshold: float = 0.01,
    sell_threshold: float = -0.01,
) -> pd.Series:
    """
    Create multi-class target: Buy=2, Hold=1, Sell=0.

    Uses ADAPTIVE thresholds based on the stock's own volatility.
    If the user passes identical buy/sell thresholds to the defaults (±1%),
    we automatically scale them to ±0.5σ of the stock's daily returns.
    This ensures a balanced label distribution across any stock.

    Example:
      - NOK ($4, low-vol): adaptive threshold might be ±0.6%
      - BTC (high-vol): adaptive threshold might be ±2.8%
    """
    import logging
    logger = logging.getLogger(__name__)

    forward_returns = df["close"].pct_change(forward_days).shift(-forward_days)

    # If user hasn't customized thresholds (still at defaults), use adaptive
    if buy_threshold == 0.01 and sell_threshold == -0.01:
        daily_returns = df["close"].pct_change().dropna()
        vol = daily_returns.std()
        # Scale by sqrt(forward_days) for multi-day horizon
        horizon_vol = vol * (forward_days ** 0.5)
        # Use ±0.5σ as threshold — gives roughly 33/33/33 distribution
        buy_threshold = max(horizon_vol * 0.5, 0.005)   # floor at 0.5%
        sell_threshold = -buy_threshold
        logger.info(
            f"Adaptive thresholds: buy={buy_threshold:.4f}, sell={sell_threshold:.4f} "
            f"(daily_vol={vol:.4f}, horizon={forward_days}d)"
        )

    target = pd.Series(1, index=df.index, name="signal")  # Default Hold
    target[forward_returns > buy_threshold] = 2   # Buy
    target[forward_returns < sell_threshold] = 0  # Sell

    # Log class distribution for debugging
    dist = target.value_counts()
    total = len(target)
    logger.info(
        f"Target distribution — Buy: {dist.get(2, 0)} ({dist.get(2, 0)/total*100:.1f}%), "
        f"Hold: {dist.get(1, 0)} ({dist.get(1, 0)/total*100:.1f}%), "
        f"Sell: {dist.get(0, 0)} ({dist.get(0, 0)/total*100:.1f}%)"
    )

    return target


# ─────────────────────────────────────────────
# WALK-FORWARD SPLIT
# ─────────────────────────────────────────────

def walk_forward_split(
    X: np.ndarray,
    y: np.ndarray,
    train_ratio: float = 0.7,
) -> tuple:
    """Simple walk-forward train/test split (no future leakage)."""
    split_idx = int(len(X) * train_ratio)
    return X[:split_idx], X[split_idx:], y[:split_idx], y[split_idx:]


# ─────────────────────────────────────────────
# MODEL FACTORY
# ─────────────────────────────────────────────

def _get_model(model_type: str, **kwargs):
    """Create a model instance by type string."""
    if model_type == "logistic":
        return LogisticSignalModel(**kwargs)
    elif model_type == "xgboost":
        return XGBoostSignalModel(use_lightgbm=False, **kwargs)
    elif model_type == "lightgbm":
        return XGBoostSignalModel(use_lightgbm=True, **kwargs)
    elif model_type == "lstm":
        if not _HAS_LSTM:
            raise RuntimeError("PyTorch is not installed. Install with: pip install torch")
        return LSTMSignalModel(use_gru=False, **kwargs)
    elif model_type == "gru":
        if not _HAS_LSTM:
            raise RuntimeError("PyTorch is not installed. Install with: pip install torch")
        return LSTMSignalModel(use_gru=True, **kwargs)
    else:
        raise ValueError(f"Unknown model type: {model_type}")


# ─────────────────────────────────────────────
# TRAINING PIPELINE
# ─────────────────────────────────────────────

async def train_model(
    ticker: str,
    model_type: str = "xgboost",
    start_date: str | None = None,
    end_date: str | None = None,
    forward_days: int = 5,
    buy_threshold: float = 0.01,
    sell_threshold: float = -0.01,
    train_ratio: float = 0.7,
    **model_kwargs,
) -> dict:
    """
    Full training pipeline:
    1. Fetch data & generate features
    2. Create signal target
    3. Walk-forward split
    4. Train model
    5. Evaluate on test set
    """
    # 1. Generate features
    df = await generate_features_for_ticker(ticker, start_date, end_date)
    feature_cols = get_feature_columns(df)

    # 2. Create target
    target = create_signal_target(df, forward_days, buy_threshold, sell_threshold)

    # 3. Prepare data
    # ffill/bfill handles warmup NaNs from long-period features (SMA200, 52w, BB-120d).
    # dropna() after fill only removes tail rows where forward-return target is NaN.
    combined = df[feature_cols].copy().ffill().bfill()
    combined["target"] = target
    combined = combined.dropna()

    if len(combined) < 60:
        raise ValueError(f"Not enough data after NaN removal: {len(combined)} rows (need >= 60)")

    X = combined[feature_cols].values
    y = combined["target"].values.astype(int)

    # 4. Walk-forward split
    X_train, X_test, y_train, y_test = walk_forward_split(X, y, train_ratio)

    # 5. Train model
    model = _get_model(model_type, **model_kwargs)
    model.fit(X_train, y_train, feature_names=feature_cols)

    # 6. Evaluate
    train_metrics = model.evaluate(X_train, y_train)
    test_metrics = model.evaluate(X_test, y_test)

    # 7. Generate predictions for full dataset
    if model_type in ("lstm", "gru"):
        # LSTM needs sequence handling — predict on test set only
        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)
        pred_dates = [str(d.date()) for d in combined.index[len(X_train) + model.sequence_length:]]
    else:
        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)
        pred_dates = [str(d.date()) for d in combined.index[len(X_train):]]

    # Remap back to labels
    label_map = {0: "sell", 1: "hold", 2: "buy"}
    signal_labels = [label_map.get(int(p), "unknown") for p in predictions]

    # ROC AUC (one-vs-rest)
    try:
        roc_auc = round(float(roc_auc_score(
            y_test[:len(predictions)], probabilities, multi_class="ovr", average="weighted"
        )), 4)
    except Exception:
        roc_auc = None

    # Model-specific extras
    extras = {}
    if model_type == "logistic":
        extras["coefficients"] = model.get_coefficients()
    elif model_type in ("xgboost", "lightgbm"):
        extras["feature_importance"] = model.get_feature_importance()
    elif model_type in ("lstm", "gru"):
        extras["training_history"] = model.training_history

    return {
        "ticker": ticker,
        "model_type": model.model_name,
        "config": {
            "forward_days": forward_days,
            "buy_threshold": buy_threshold,
            "sell_threshold": sell_threshold,
            "train_ratio": train_ratio,
        },
        "data_summary": {
            "total_rows": int(len(combined)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "num_features": len(feature_cols),
            "target_distribution": {
                "buy": int((y == 2).sum()),
                "hold": int((y == 1).sum()),
                "sell": int((y == 0).sum()),
            },
        },
        "train_metrics": _sanitize_metrics(train_metrics),
        "test_metrics": _sanitize_metrics(test_metrics),
        "roc_auc": roc_auc,
        "predictions": {
            "dates": pred_dates[:len(signal_labels)],
            "signals": signal_labels,
            "probabilities": {
                "sell": [round(float(p[0]), 4) for p in probabilities] if len(probabilities) > 0 else [],
                "hold": [round(float(p[1]), 4) for p in probabilities] if len(probabilities) > 0 else [],
                "buy": [round(float(p[2]), 4) for p in probabilities] if len(probabilities) > 0 else [],
            },
        },
        **extras,
    }


def _sanitize_metrics(metrics: dict) -> dict:
    """Ensure all metric values are JSON-serializable native Python types."""
    sanitized = {}
    for key, value in metrics.items():
        if isinstance(value, dict):
            sanitized[key] = _sanitize_metrics(value)
        elif isinstance(value, list):
            sanitized[key] = [
                [int(v) if isinstance(v, (np.integer,)) else float(v) if isinstance(v, (np.floating,)) else v for v in row]
                if isinstance(row, list) else
                int(row) if isinstance(row, (np.integer,)) else
                float(row) if isinstance(row, (np.floating,)) else row
                for row in value
            ]
        elif isinstance(value, (np.integer,)):
            sanitized[key] = int(value)
        elif isinstance(value, (np.floating,)):
            sanitized[key] = float(value)
        else:
            sanitized[key] = value
    return sanitized


# ─────────────────────────────────────────────
# ANOMALY DETECTION
# ─────────────────────────────────────────────

async def detect_anomalies(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
    contamination: float = 0.05,
) -> dict:
    """Run Isolation Forest anomaly detection on feature space."""
    df = await generate_features_for_ticker(ticker, start_date, end_date)
    feature_cols = get_feature_columns(df)

    feature_df = df[feature_cols].dropna()
    X = feature_df.values

    detector = AnomalyDetector(contamination=contamination)
    detector.fit(X, feature_names=feature_cols)
    result = detector.detect(X)

    # Add dates to anomalies
    dates = [str(d.date()) for d in feature_df.index]
    result["dates"] = dates
    result["anomaly_dates"] = [dates[i] for i in result["anomaly_indices"]]

    return {"ticker": ticker, **result}


# ─────────────────────────────────────────────
# MODEL COMPARISON
# ─────────────────────────────────────────────

async def compare_models(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
    model_types: list[str] = None,
    **kwargs,
) -> dict:
    """Train and compare multiple models on the same data."""
    if model_types is None:
        model_types = ["logistic", "xgboost", "lightgbm"]

    results = []
    for model_type in model_types:
        try:
            result = await train_model(
                ticker=ticker,
                model_type=model_type,
                start_date=start_date,
                end_date=end_date,
                **kwargs,
            )
            results.append({
                "model": result["model_type"],
                "test_accuracy": result["test_metrics"]["accuracy"],
                "test_precision": result["test_metrics"]["precision"],
                "test_recall": result["test_metrics"]["recall"],
                "test_f1": result["test_metrics"]["f1_score"],
                "roc_auc": result["roc_auc"],
                "train_accuracy": result["train_metrics"]["accuracy"],
            })
        except Exception as e:
            results.append({
                "model": model_type,
                "error": str(e),
            })

    return {
        "ticker": ticker,
        "comparison": results,
        "best_model": max(
            [r for r in results if "error" not in r],
            key=lambda x: x["test_f1"],
            default=None,
        ),
    }
