"""
QuantScope — Time Series Forecasting Service
Prophet, SARIMA, and LSTM-based forecasting with decomposition and error metrics.
"""

import numpy as np
import pandas as pd

try:
    import torch
    import torch.nn as nn
    _HAS_TORCH = True
except ImportError:
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]
    _HAS_TORCH = False

try:
    from prophet import Prophet
    _HAS_PROPHET = True
except ImportError:
    Prophet = None  # type: ignore[assignment]
    _HAS_PROPHET = False

from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.statespace.sarimax import SARIMAX
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error

from app.services.data_pipeline import fetch_ohlcv, handle_missing_data


# ─────────────────────────────────────────────
# FORECASTING METRICS
# ─────────────────────────────────────────────

def compute_forecast_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict:
    """Compute RMSE, MAE, MAPE for forecast evaluation."""
    rmse = float(np.sqrt(mean_squared_error(actual, predicted)))
    mae = float(mean_absolute_error(actual, predicted))

    # MAPE (avoid division by zero)
    mask = actual != 0
    mape = float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)

    return {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "mape": round(mape, 2),
    }


# ─────────────────────────────────────────────
# STL DECOMPOSITION
# ─────────────────────────────────────────────

def decompose_timeseries(df: pd.DataFrame, period: int = 21) -> dict:
    """
    STL decomposition into trend, seasonal, and residual components.
    Default period=21 (approx monthly trading days).
    """
    close = df["close"].dropna()

    stl = STL(close, period=period, robust=True)
    result = stl.fit()

    dates = [str(d.date()) for d in close.index]

    return {
        "dates": dates,
        "observed": [round(float(v), 4) for v in close.values],
        "trend": [round(float(v), 4) for v in result.trend],
        "seasonal": [round(float(v), 4) for v in result.seasonal],
        "residual": [round(float(v), 4) for v in result.resid],
        "period": period,
    }


# ─────────────────────────────────────────────
# PROPHET FORECAST
# ─────────────────────────────────────────────

def forecast_prophet(
    df: pd.DataFrame,
    horizon: int = 30,
) -> dict:
    """Facebook Prophet forecast with confidence intervals."""
    if not _HAS_PROPHET:
        raise RuntimeError(
            "Prophet is not installed. Install it with: pip install prophet"
        )
    close = df["close"].dropna()

    # Prophet requires columns: ds, y
    prophet_df = pd.DataFrame({
        "ds": close.index,
        "y": close.values,
    })

    model = Prophet(
        daily_seasonality=False,
        weekly_seasonality=True,
        yearly_seasonality=True,
        changepoint_prior_scale=0.05,
    )
    model.fit(prophet_df)

    # Create future dates (business days)
    future = model.make_future_dataframe(periods=horizon, freq="B")
    forecast = model.predict(future)

    # Split into historical fit and future prediction
    n_hist = len(prophet_df)
    hist_dates = [str(d.date()) for d in forecast["ds"][:n_hist]]
    future_dates = [str(d.date()) for d in forecast["ds"][n_hist:]]

    # Metrics on historical fit
    actual = close.values
    fitted = forecast["yhat"][:n_hist].values
    metrics = compute_forecast_metrics(actual, fitted)

    return {
        "model": "Prophet",
        "horizon": horizon,
        "historical": {
            "dates": hist_dates,
            "actual": [round(float(v), 4) for v in actual],
            "fitted": [round(float(v), 4) for v in fitted],
        },
        "forecast": {
            "dates": future_dates,
            "predicted": [round(float(v), 4) for v in forecast["yhat"][n_hist:].values],
            "lower_ci": [round(float(v), 4) for v in forecast["yhat_lower"][n_hist:].values],
            "upper_ci": [round(float(v), 4) for v in forecast["yhat_upper"][n_hist:].values],
        },
        "metrics": metrics,
        "components": {
            "trend": [round(float(v), 4) for v in forecast["trend"].values],
            "weekly": [round(float(v), 4) for v in forecast["weekly"].values] if "weekly" in forecast.columns else [],
            "yearly": [round(float(v), 4) for v in forecast["yearly"].values] if "yearly" in forecast.columns else [],
        },
    }


# ─────────────────────────────────────────────
# SARIMA FORECAST
# ─────────────────────────────────────────────

def forecast_sarima(
    df: pd.DataFrame,
    horizon: int = 30,
    order: tuple = (1, 1, 1),
    seasonal_order: tuple = (1, 1, 1, 21),
) -> dict:
    """SARIMA forecast with confidence intervals."""
    close = df["close"].dropna()

    model = SARIMAX(
        close,
        order=order,
        seasonal_order=seasonal_order,
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    results = model.fit(disp=False, maxiter=200)

    # In-sample fit
    fitted = results.fittedvalues

    # Forecast
    forecast_result = results.get_forecast(steps=horizon)
    forecast_mean = forecast_result.predicted_mean
    forecast_ci = forecast_result.conf_int(alpha=0.05)

    # Generate future dates
    last_date = close.index[-1]
    future_dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=horizon)

    # Metrics
    actual = close.values[len(close) - len(fitted):]
    fitted_vals = fitted.values[len(fitted) - len(actual):]
    metrics = compute_forecast_metrics(actual, fitted_vals)

    return {
        "model": "SARIMA",
        "horizon": horizon,
        "order": list(order),
        "seasonal_order": list(seasonal_order),
        "historical": {
            "dates": [str(d.date()) for d in close.index],
            "actual": [round(float(v), 4) for v in close.values],
            "fitted": [round(float(v), 4) if pd.notna(v) else None for v in fitted],
        },
        "forecast": {
            "dates": [str(d.date()) for d in future_dates],
            "predicted": [round(float(v), 4) for v in forecast_mean.values],
            "lower_ci": [round(float(v), 4) for v in forecast_ci.iloc[:, 0].values],
            "upper_ci": [round(float(v), 4) for v in forecast_ci.iloc[:, 1].values],
        },
        "metrics": metrics,
        "aic": round(float(results.aic), 2),
        "bic": round(float(results.bic), 2),
    }


# ─────────────────────────────────────────────
# LSTM FORECAST (Regression)
# ─────────────────────────────────────────────

# Only define LSTM class if torch is available
if _HAS_TORCH:
    class _LSTMForecaster(nn.Module):
        def __init__(self, input_size=1, hidden_size=50, num_layers=2, dropout=0.2):
            super().__init__()
            self.lstm = nn.LSTM(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
                dropout=dropout if num_layers > 1 else 0,
            )
            self.fc = nn.Linear(hidden_size, 1)

        def forward(self, x):
            out, _ = self.lstm(x)
            return self.fc(out[:, -1, :])


def forecast_lstm(
    df: pd.DataFrame,
    horizon: int = 30,
    lookback: int = 60,
    hidden_size: int = 50,
    epochs: int = 50,
    learning_rate: float = 0.001,
) -> dict:
    """PyTorch LSTM regression forecast."""
    if not _HAS_TORCH:
        raise RuntimeError(
            "PyTorch is not installed. Install it with: pip install torch"
        )
    close = df["close"].dropna().values.reshape(-1, 1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Scale data
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(close)

    # Create sequences
    X, y = [], []
    for i in range(lookback, len(scaled)):
        X.append(scaled[i - lookback:i])
        y.append(scaled[i])

    X = np.array(X)
    y = np.array(y)

    # Train/test split (last 20% for validation)
    split = int(len(X) * 0.8)
    X_train, X_val = X[:split], X[split:]
    y_train, y_val = y[:split], y[split:]

    # To tensors
    X_train_t = torch.FloatTensor(X_train).to(device)
    y_train_t = torch.FloatTensor(y_train).to(device)

    # Build model
    model = _LSTMForecaster(hidden_size=hidden_size).to(device)
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)

    # Train
    training_history = []
    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        output = model(X_train_t)
        loss = criterion(output, y_train_t)
        loss.backward()
        optimizer.step()

        if (epoch + 1) % 10 == 0:
            training_history.append({
                "epoch": epoch + 1,
                "loss": round(float(loss.item()), 6),
            })

    # Evaluate on validation
    model.eval()
    with torch.no_grad():
        X_val_t = torch.FloatTensor(X_val).to(device)
        val_pred = model(X_val_t).cpu().numpy()

    val_actual = scaler.inverse_transform(y_val)
    val_predicted = scaler.inverse_transform(val_pred)
    metrics = compute_forecast_metrics(val_actual.flatten(), val_predicted.flatten())

    # Forecast future
    last_sequence = torch.FloatTensor(scaled[-lookback:].reshape(1, lookback, 1)).to(device)
    future_preds = []

    with torch.no_grad():
        current_seq = last_sequence.clone()
        for _ in range(horizon):
            pred = model(current_seq)
            future_preds.append(pred.item())
            # Shift window
            new_seq = torch.cat([current_seq[:, 1:, :], pred.unsqueeze(1)], dim=1)
            current_seq = new_seq

    future_preds_inv = scaler.inverse_transform(np.array(future_preds).reshape(-1, 1)).flatten()

    # Future dates
    dates = df["close"].dropna().index
    last_date = dates[-1]
    future_dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=horizon)

    return {
        "model": "LSTM",
        "horizon": horizon,
        "lookback": lookback,
        "historical": {
            "dates": [str(d.date()) for d in dates],
            "actual": [round(float(v), 4) for v in close.flatten()],
        },
        "validation": {
            "dates": [str(d.date()) for d in dates[lookback + split:]],
            "actual": [round(float(v), 4) for v in val_actual.flatten()],
            "predicted": [round(float(v), 4) for v in val_predicted.flatten()],
        },
        "forecast": {
            "dates": [str(d.date()) for d in future_dates],
            "predicted": [round(float(v), 4) for v in future_preds_inv],
        },
        "metrics": metrics,
        "training_history": training_history,
    }


# ─────────────────────────────────────────────
# COMBINED PIPELINE
# ─────────────────────────────────────────────

async def run_forecast(
    ticker: str,
    model_type: str = "prophet",
    horizon: int = 30,
    start_date: str | None = None,
    end_date: str | None = None,
    **kwargs,
) -> dict:
    """Run forecasting pipeline for a given ticker and model."""
    df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
    df, _ = handle_missing_data(df)

    if model_type == "prophet":
        return {"ticker": ticker, **forecast_prophet(df, horizon=horizon)}
    elif model_type == "sarima":
        return {"ticker": ticker, **forecast_sarima(df, horizon=horizon, **kwargs)}
    elif model_type == "lstm":
        return {"ticker": ticker, **forecast_lstm(df, horizon=horizon, **kwargs)}
    else:
        raise ValueError(f"Unknown forecast model: {model_type}")


async def run_decomposition(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
    period: int = 21,
) -> dict:
    """Run STL decomposition on a ticker."""
    df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
    df, _ = handle_missing_data(df)
    return {"ticker": ticker, **decompose_timeseries(df, period=period)}
