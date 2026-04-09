# QuantScope — Current State Reference

> **Last updated:** March 2026  
> A complete, honest record of what exists and works in the project right now.

---

## 🏗️ Project Structure

```
QuantScope/
├── backend/                    # FastAPI Python server
│   ├── app/
│   │   ├── main.py             # App entry point, CORS, router registration
│   │   ├── config.py           # Settings (ports, URLs)
│   │   ├── models/schemas.py   # Pydantic request/response models
│   │   ├── routers/            # API route handlers
│   │   │   ├── data.py         # OHLCV, search, EDA, quality
│   │   │   ├── features.py     # Feature engineering
│   │   │   ├── signals.py      # ML model training & signals
│   │   │   ├── backtest.py     # Backtesting engine
│   │   │   └── forecast.py     # Forecasting models
│   │   └── services/           # Business logic
│   │       ├── data_pipeline.py        # yfinance fetching, caching, EDA
│   │       ├── exchange_info.py        # Market hours, timezone, status
│   │       ├── feature_engineering.py # Technical indicators & features
│   │       ├── ml_signals.py          # XGBoost, LightGBM, Logistic, LSTM
│   │       ├── backtesting.py         # Strategy backtester + Monte Carlo
│   │       └── forecasting.py         # Prophet, SARIMA, LSTM forecast
│   └── data/                   # Parquet cache files (auto-created)
│
├── frontend/                   # Next.js 15 app
│   └── src/
│       ├── app/                # Next.js pages (App Router)
│       │   ├── page.tsx        # Dashboard (main page)
│       │   ├── globals.css     # Design system CSS
│       │   ├── data/page.tsx   # Raw data table view
│       │   ├── features/page.tsx # Feature engineering page
│       │   ├── signals/page.tsx  # ML signals page
│       │   ├── backtest/page.tsx # Backtest page
│       │   └── forecast/page.tsx # Forecast page
│       ├── components/
│       │   ├── AppShell.tsx    # Layout wrapper + global state
│       │   ├── Topbar.tsx      # Navigation bar
│       │   ├── Sidebar.tsx     # Ticker search, layout + period picker
│       │   ├── WorkspaceContext.tsx # Multi-pane state management
│       │   ├── LayoutIcon.tsx  # SVG grid layout previews
│       │   ├── TickerPanel.tsx # Individual chart panel (multi-pane)
│       │   ├── PlotlyChart.tsx # Plotly wrapper component
│       │   └── MetricCard.tsx  # Key metric display card
│       └── lib/api.ts          # All API call functions
│
└── design.md                   # QuantCodex design system specification
```

---

## 🚀 How to Run

### Backend
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm run dev -- -p 3000
```
- App: http://localhost:3000

---

## ✅ What Works (Confirmed Functional)

### Dashboard (Home Page — `/`)

| Feature | Status | Notes |
|---------|--------|-------|
| Ticker Search (auto-suggest) | ✅ Working | Debounced 300ms, shows up to 8 results |
| Layout selector (1×1, 2×1, 2×2) | ✅ Working | 3 preset grid layouts via sidebar SVG icons |
| Single-pane view (1×1) | ✅ Working | Full dashboard with chart + metrics |
| Multi-pane view (2×1, 2×2) | ✅ Working | Each panel independent |
| Drag-and-drop ticker to panel | ✅ Working | Uses `application/x-ticker` MIME type |
| Empty panel placeholder | ✅ Working | "Drag a ticker here" + chart SVG icon |
| "No ticker selected" empty state | ✅ Working | Shows on first load — no hardcoded default |
| Candle chart | ✅ Working | Plotly candlestick with green/red colors |
| Line chart | ✅ Working | Plotly scatter with line mode |
| Area/Mountain chart | ✅ Working | Plotly scatter with fill to zero |
| Period selector (sidebar) | ✅ Working | 1D, 5D, 1M, 6M, YTD, 1Y, 5Y, Max |
| Period selector (per panel footer) | ✅ Working | 1D, 5D, 1M, 6M, 1Y, 5Y (compact) |
| Volume bar chart | ✅ Working | Shown in single-pane view below price |
| Last price + daily change % | ✅ Working | In panel header + main view |
| Market status indicator | ✅ Working | Exchange name, flag, OPEN/CLOSED badge, local time |
| Market hours display | ✅ Working | Shows opening/closing time in exchange timezone |
| "Reopens Monday" weekend notice | ✅ Working | Shows on weekends/after hours |
| Metadata cards | ✅ Working | Ann. return, volatility, Sharpe, Skew, Data Quality |
| Dark/Light theme toggle | ✅ Working | Toggle in Topbar |

### Data Page (`/data`)

| Feature | Status | Notes |
|---------|--------|-------|
| Raw OHLCV data table | ✅ Working | Date, Open, High, Low, Close, Volume |
| Data quality score | ✅ Working | 0–100% score with completeness |
| Missing data report | ✅ Working | Null count, gap analysis |
| Outlier detection | ✅ Working | IQR + Z-score methods |
| Distribution stats | ✅ Working | Mean, std, skew, kurtosis, percentiles |
| ACF / PACF analysis | ✅ Working | Autocorrelation charts for returns |
| Rolling statistics | ✅ Working | 20-day rolling mean, std, Sharpe |

### Features Page (`/features`)

| Feature | Status | Notes |
|---------|--------|-------|
| Technical indicators | ✅ Working | RSI, MACD, Bollinger Bands, ATR, Stochastic |
| Momentum features | ✅ Working | Rate of change, momentum scores |
| Volume features | ✅ Working | OBV, Volume ratio, Force Index |
| Volatility features | ✅ Working | Historical volatility, volatility ratio |
| Feature importance chart | ✅ Working | XGBoost-based importance ranking |
| Feature correlation heatmap | ✅ Working | Plotly heatmap |

### Signals Page (`/signals`)

| Feature | Status | Notes |
|---------|--------|-------|
| Logistic Regression | ✅ Working | Train + predict BUY/HOLD/SELL |
| XGBoost | ✅ Working | Gradient boosted tree classifier |
| LightGBM | ✅ Working | Fast gradient boosting |
| LSTM | ✅ Working | Deep learning sequence model |
| GRU | ✅ Working | Gated Recurrent Unit model |
| Accuracy metrics | ✅ Working | Accuracy, precision, recall, F1 |
| Confusion matrix | ✅ Working | Visual 3×3 matrix |
| Signal chart overlay | ✅ Working | BUY/SELL markers on price chart |
| Model comparison | ✅ Working | Multiple models trained side-by-side |
| Anomaly detection | ✅ Working | Isolation Forest on OHLCV data |

### Backtest Page (`/backtest`)

| Feature | Status | Notes |
|---------|--------|-------|
| Strategy backtesting | ✅ Working | ML signal-based long/short strategy |
| Equity curve chart | ✅ Working | Portfolio value vs Buy-and-Hold |
| Drawdown chart | ✅ Working | % drawdown over time |
| Performance metrics | ✅ Working | Total return, Sharpe, max drawdown, win rate |
| Monte Carlo permutation test | ✅ Working | 500 perms, p-value output |
| Trade log table | ✅ Working | Entry/exit dates, P&L per trade |

### Forecast Page (`/forecast`)

| Feature | Status | Notes |
|---------|--------|-------|
| Prophet model | ✅ Working | Facebook Prophet time series forecast |
| SARIMA model | ✅ Working | Seasonal ARIMA |
| LSTM forecast | ✅ Working | Deep learning forecasting |
| Forecast chart | ✅ Working | Historical + future projection |
| STL decomposition | ✅ Working | Trend, seasonal, residual components |
| Forecast accuracy metrics | ✅ Working | RMSE, MAE, MAPE |

---

## 🔴 Known Bugs (Confirmed Broken)

| Bug | Description | Priority |
|-----|-------------|----------|
| **1D intraday chart** | Switching to 1D period shows data from whichever period was previously selected, not actual today's intraday data | 🔴 High |
| **1D closed market fallback** | On weekends or after market close, 1D shows nothing useful instead of last trading session's data | 🔴 High |

---

## 🟡 Incomplete / Partially Working

| Feature | Gap | Effort to Fix |
|---------|-----|---------------|
| Workspace state persistence | Refreshing page wipes all panels back to empty | Medium |
| Volume in multi-pane panels | TickerPanel shows price chart only; no volume subplot | Low |
| Panel reorder/resize | Grid layout is fixed; cannot drag panels to swap | High |
| Search → add to next empty slot | In multi-pane mode, clicking a result doesn't auto-fill the next empty slot | Medium |
| MAX period in panel footer | Footer has 6 period buttons but MAX is missing | Low |
| Export (CSV/PDF) | No export functionality on any page | Medium |

---

## 🔌 Backend API Quick Reference

**Base URL:** `http://localhost:8000`

```
GET  /api/health
GET  /api/data/search?q={query}
GET  /api/data/info/{ticker}
GET  /api/data/ohlcv/{ticker}?period=1y
POST /api/data/fetch              body: {ticker, period}
GET  /api/data/eda/{ticker}
GET  /api/data/quality/{ticker}
GET  /api/data/outliers/{ticker}
GET  /api/data/distribution/{ticker}
GET  /api/data/acf/{ticker}
GET  /api/data/market-info/{ticker}

POST /api/features/compute        body: {ticker, period}
GET  /api/features/importance/{ticker}
GET  /api/features/correlation/{ticker}

POST /api/signals/train           body: {ticker, model_type, forward_days}
POST /api/signals/compare         body: {ticker, model_types: []}
GET  /api/signals/anomalies/{ticker}

POST /api/backtest/run            body: {ticker, initial_capital, monte_carlo_perms}

POST /api/forecast/run            body: {ticker, model_type, horizon}
GET  /api/forecast/decomposition/{ticker}
```

**Supported period values:** `1d`, `5d`, `1mo`, `6mo`, `ytd`, `1y`, `5y`, `max`  
**Supported model_type (signals):** `logistic`, `xgboost`, `lightgbm`, `lstm`, `gru`  
**Supported model_type (forecast):** `prophet`, `sarima`, `lstm`

---

## 🎨 Design System Summary (QuantCodex)

**Fonts:** IBM Plex Sans (UI) · JetBrains Mono (numbers/tickers)

**Key rules:**
- Max border-radius: **6px** (`--radius-md`)
- Max font-weight: **600** (never 700 or 800)
- Primary action color: **`#0a0a0a`** (black, not blue)
- No gradients on any surface or button
- No glassmorphism
- No emoji in production UI

---

## 📦 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, TypeScript, Plotly.js |
| Styling | Vanilla CSS with CSS custom properties |
| Backend | FastAPI (Python 3.11+) |
| Data Source | yfinance (Yahoo Finance API wrapper) |
| Cache | Apache Parquet via pyarrow |
| ML | scikit-learn, XGBoost, LightGBM, PyTorch |
| Forecasting | Prophet, statsmodels (SARIMA), PyTorch |
| Timezones | zoneinfo (Python stdlib) |
| Package Manager | pip (backend), npm (frontend) |
