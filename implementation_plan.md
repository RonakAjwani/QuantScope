# QuantScope — Service-Oriented Architecture Migration Plan

> **Type**: Implementation Plan — Incremental SOA Migration  
> **Date**: 2026-06-06  
> **Scope**: Backend restructure + infrastructure. Frontend changes minimal.  
> **Verified against**: Every source file in the repository.

---

## Table of Contents

- [1. Current State Dependency Map](#1-current-state-dependency-map)
- [2. Target Architecture](#2-target-architecture)
- [3. Service Definitions](#3-service-definitions)
- [4. Phase 0: Hardening Sprint](#4-phase-0-hardening-sprint)
- [5. Phase 1: Async Compute Layer](#5-phase-1-async-compute-layer)
- [6. Phase 2: Redis Cache + Shared Library](#6-phase-2-redis-cache--shared-library)
- [7. Phase 3: Service Extraction](#7-phase-3-service-extraction)
- [8. Azure Deployment & Cost Control](#8-azure-deployment--cost-control)
- [9. Testing Strategy](#9-testing-strategy)
- [10. Rollback Strategy](#10-rollback-strategy)
- [11. Branch Strategy](#11-branch-strategy)
- [12. Immediate Next 10 Tasks](#12-immediate-next-10-tasks)
- [13. Risks & Mitigations](#13-risks--mitigations)

---

# 1. Current State Dependency Map

This is the exact import graph of the backend, traced from every file. This graph drives all service boundary decisions.

```mermaid
graph TD
    subgraph "Routers (thin API layer)"
        R_DATA["routers/data.py"]
        R_FEAT["routers/features.py"]
        R_SIG["routers/signals.py"]
        R_BT["routers/backtest.py"]
        R_FC["routers/forecast.py"]
        R_RES["routers/research.py"]
    end

    subgraph "Services"
        S_DP["services/data_pipeline.py<br/>527 lines"]
        S_EI["services/exchange_info.py<br/>7.9KB"]
        S_FE["services/feature_engineering.py<br/>571 lines"]
        S_ML["services/ml_signals.py<br/>345 lines"]
        S_BT["services/backtesting.py<br/>296 lines"]
        S_SB["services/strategy_backtesting.py<br/>399 lines"]
        S_FC["services/forecasting.py<br/>376 lines"]
        S_PC["services/peer_comparison.py<br/>548 lines"]
    end

    subgraph "ML Models"
        ML_LR["ml/logistic.py"]
        ML_XG["ml/xgboost_model.py"]
        ML_IF["ml/isolation_forest.py"]
        ML_LS["ml/lstm_model.py (optional)"]
    end

    subgraph "Strategies"
        ST_BASE["strategies/base.py"]
        ST_REG["strategies/registry.py"]
        ST_MA["strategies/ma_crossover.py"]
        ST_MOM["strategies/momentum.py"]
        ST_MR["strategies/mean_reversion.py"]
    end

    R_DATA --> S_DP
    R_DATA --> S_EI
    R_FEAT --> S_FE
    R_SIG --> S_ML
    R_BT --> S_BT
    R_FC --> S_FC
    R_RES --> S_SB
    R_RES --> S_PC
    R_RES --> ST_REG

    S_FE --> S_DP
    S_ML --> S_FE
    S_ML --> ML_LR
    S_ML --> ML_XG
    S_ML --> ML_IF
    S_ML --> ML_LS
    S_BT --> S_DP
    S_BT --> S_FE
    S_BT --> S_ML
    S_SB --> S_BT
    S_SB --> S_FE
    S_SB --> S_DP
    S_SB --> ST_REG
    S_FC --> S_DP
    S_PC --> S_EI

    style S_DP fill:#0f3460,color:#fff
    style S_FE fill:#533483,color:#fff
    style S_ML fill:#e94560,color:#fff
    style S_BT fill:#e94560,color:#fff
    style S_SB fill:#e94560,color:#fff
    style S_FC fill:#e94560,color:#fff
```

### Key observations from the dependency graph

| Observation | Implication |
|-------------|-------------|
| `feature_engineering.py` depends on `data_pipeline.py` only | Clean cut point — data is the foundation layer |
| `ml_signals.py` depends on `feature_engineering.py` + `ml/*.py` | ML, backtesting, forecasting form a tight compute cluster |
| `backtesting.py` depends on `data_pipeline.py` + `feature_engineering.py` + `ml_signals.py` | The entire compute chain is: data → features → signals → backtest |
| `strategy_backtesting.py` depends on `backtesting.py` + `feature_engineering.py` + `strategies/` | Same compute cluster |
| `forecasting.py` depends on `data_pipeline.py` only | Could be isolated, but it's still compute-heavy (Prophet, SARIMA) |
| `peer_comparison.py` depends on `exchange_info.py` only (+ yfinance directly) | Clean isolation from compute |
| Every heavy service ultimately depends on `data_pipeline.py` | Data pipeline is the shared foundation |

---

# 2. Target Architecture

## Minimum Viable SOA (End of Phase 2)

All in the same monolith container, but with internal async boundaries:

```
┌─────────────────────────────────────────────────────┐
│                  QuantScope Monolith                 │
│                                                     │
│  ┌───────────────┐   ┌────────────────────────────┐ │
│  │  API Layer     │   │  Async Job Engine          │ │
│  │  (routers/)    │──▶│  (jobs/engine.py)          │ │
│  │  sync response │   │  asyncio.create_task()     │ │
│  └───────────────┘   │  ML, Backtest, Forecast     │ │
│         │            └────────────────────────────┘ │
│         ▼                                           │
│  ┌───────────────┐   ┌────────────────────────────┐ │
│  │  Data Layer    │   │  Redis Cache              │ │
│  │  (data_pipeline)◀─▶│  (OHLCV, peers, features) │ │
│  └───────────────┘   └────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

## Full SOA (End of Phase 3)

```mermaid
graph LR
    FE["Frontend<br/>(Vercel)"]

    subgraph "Azure Container Apps"
        GW["Service A<br/>API Gateway<br/>0.25 vCPU / 0.5 GB"]
        CW["Service B<br/>Compute Worker<br/>1 vCPU / 2 GB<br/>scale-to-zero"]
        SW["Service C<br/>Scheduler Worker<br/>0.25 vCPU / 0.5 GB<br/>(Phase 2 features)"]
    end

    REDIS["Azure Cache<br/>for Redis<br/>Basic C0"]

    FE -->|"HTTPS"| GW
    GW -->|"sync HTTP (data, peers)"| GW
    GW -->|"Redis job queue"| REDIS
    CW -->|"polls jobs"| REDIS
    CW -->|"writes results"| REDIS
    GW -->|"reads results"| REDIS
    SW -->|"cron: cache warming"| REDIS
    GW -->|"cache reads/writes"| REDIS

    style GW fill:#1a1a2e,color:#fff
    style CW fill:#0f3460,color:#fff
    style SW fill:#16213e,color:#fff
    style REDIS fill:#e94560,color:#fff
```

---

# 3. Service Definitions

## Service A: API Gateway

**Purpose**: All HTTP-facing endpoints. Lightweight request handling, CORS, rate limiting, response serialisation, job submission, job polling. Also handles data and peer endpoints directly (they're fast enough to stay in-process).

### What stays in Service A

| Category | Files | Rationale |
|----------|-------|-----------|
| **Entry point** | [main.py](file:///c:/Projects/QuantScope/backend/app/main.py) | FastAPI app, CORS, health check |
| **Config** | [config.py](file:///c:/Projects/QuantScope/backend/app/config.py) | Per-service env vars |
| **All routers** | [data.py](file:///c:/Projects/QuantScope/backend/app/routers/data.py), [features.py](file:///c:/Projects/QuantScope/backend/app/routers/features.py), [signals.py](file:///c:/Projects/QuantScope/backend/app/routers/signals.py), [backtest.py](file:///c:/Projects/QuantScope/backend/app/routers/backtest.py), [forecast.py](file:///c:/Projects/QuantScope/backend/app/routers/forecast.py), [research.py](file:///c:/Projects/QuantScope/backend/app/routers/research.py) | Thin routing layer — compute routers become job submission proxies |
| **Schemas** | [schemas.py](file:///c:/Projects/QuantScope/backend/app/models/schemas.py) | Request/response validation |
| **Data pipeline** | [data_pipeline.py](file:///c:/Projects/QuantScope/backend/app/services/data_pipeline.py) | Sub-second responses, caches well, needed by every route |
| **Exchange info** | [exchange_info.py](file:///c:/Projects/QuantScope/backend/app/services/exchange_info.py) | Lightweight, no compute |
| **Peer comparison** | [peer_comparison.py](file:///c:/Projects/QuantScope/backend/app/services/peer_comparison.py) | External API calls but results cache well; not compute-heavy |
| **Strategy registry** | [strategies/registry.py](file:///c:/Projects/QuantScope/backend/app/strategies/registry.py), [strategies/base.py](file:///c:/Projects/QuantScope/backend/app/strategies/base.py) | Used by `/research/templates` (GET, no compute) |
| **Jobs engine** | `app/jobs/engine.py` (**NEW**) | Job submission, polling, result retrieval |
| **Jobs router** | `app/routers/jobs.py` (**NEW**) | `/api/jobs/{job_id}` polling endpoint |

**Container**: 0.25 vCPU, 0.5 GB RAM, min 1 replica, max 3 replicas  
**Dependencies**: fastapi, uvicorn, yfinance, pandas, numpy, scipy, statsmodels, pydantic, redis, slowapi  
**Does NOT need**: TA-Lib, scikit-learn, xgboost, lightgbm, prophet

### What gets extracted to Service B

All heavy compute:

| Category | Files | Rationale |
|----------|-------|-----------|
| **Feature engineering** | [feature_engineering.py](file:///c:/Projects/QuantScope/backend/app/services/feature_engineering.py) | Requires TA-Lib C library. CPU-intensive for 571 lines of indicator generation. |
| **ML signals** | [ml_signals.py](file:///c:/Projects/QuantScope/backend/app/services/ml_signals.py) | Trains 3 ML models, runs prediction, computes ROC AUC |
| **ML models** | [ml/logistic.py](file:///c:/Projects/QuantScope/backend/app/ml/logistic.py), [ml/xgboost_model.py](file:///c:/Projects/QuantScope/backend/app/ml/xgboost_model.py), [ml/isolation_forest.py](file:///c:/Projects/QuantScope/backend/app/ml/isolation_forest.py), [ml/lstm_model.py](file:///c:/Projects/QuantScope/backend/app/ml/lstm_model.py) | Model implementations |
| **Backtesting** | [backtesting.py](file:///c:/Projects/QuantScope/backend/app/services/backtesting.py) | Monte Carlo: 500 iterations × full backtest = 10-30s |
| **Strategy backtesting** | [strategy_backtesting.py](file:///c:/Projects/QuantScope/backend/app/services/strategy_backtesting.py) | Sensitivity grid: up to 9 backtests per call |
| **Strategy templates** | [strategies/ma_crossover.py](file:///c:/Projects/QuantScope/backend/app/strategies/ma_crossover.py), [strategies/momentum.py](file:///c:/Projects/QuantScope/backend/app/strategies/momentum.py), [strategies/mean_reversion.py](file:///c:/Projects/QuantScope/backend/app/strategies/mean_reversion.py) | Signal generation for backtests |
| **Forecasting** | [forecasting.py](file:///c:/Projects/QuantScope/backend/app/services/forecasting.py) | Prophet: 5-15s. SARIMA: 3-10s. |

**Container**: 1 vCPU, 2 GB RAM, **min 0 replicas (scale-to-zero)**, max 2 replicas  
**Dependencies**: TA-Lib (C library), scikit-learn, xgboost, lightgbm, prophet, statsmodels, numpy, pandas, redis  
**Does NOT need**: fastapi, uvicorn, yfinance (gets data from Redis cache)

### What goes into Service C (later)

| Category | Files | Rationale |
|----------|-------|-----------|
| **Scheduler** | `worker/scheduler.py` (**NEW, Phase 2**) | Cron-based cache warming, alert evaluation |
| **Alert evaluator** | `worker/alerts.py` (**NEW, Phase 2**) | Smart watchlist condition checking |
| **Cache warmer** | `worker/cache_warmer.py` (**NEW, Phase 2**) | Pre-fetch popular tickers during off-hours |

**Container**: 0.25 vCPU, 0.5 GB RAM, min 0, max 1  
**Dependencies**: redis, yfinance, schedule/APScheduler  
**Timeline**: Only created when Phase 2 features (watchlist, alerts) are built

---

## Exact File-to-Service Assignment Table

This is the definitive mapping. Every file in `backend/app/` is accounted for.

| File | Service A (Gateway) | Service B (Compute) | Service C (Scheduler) | Shared Package |
|------|:---:|:---:|:---:|:---:|
| `app/__init__.py` | ✅ | ✅ | ✅ | — |
| `app/main.py` | ✅ | — | — | — |
| `app/config.py` | — | — | — | ✅ |
| `app/models/__init__.py` | — | — | — | ✅ |
| `app/models/schemas.py` | — | — | — | ✅ |
| `app/routers/__init__.py` | ✅ | — | — | — |
| `app/routers/data.py` | ✅ | — | — | — |
| `app/routers/features.py` | ✅ (proxy) | — | — | — |
| `app/routers/signals.py` | ✅ (proxy) | — | — | — |
| `app/routers/backtest.py` | ✅ (proxy) | — | — | — |
| `app/routers/forecast.py` | ✅ (proxy) | — | — | — |
| `app/routers/research.py` | ✅ (partial) | — | — | — |
| `app/routers/jobs.py` (**NEW**) | ✅ | — | — | — |
| `app/services/__init__.py` | ✅ | ✅ | — | — |
| `app/services/data_pipeline.py` | ✅ | ✅ (copy) | — | — |
| `app/services/exchange_info.py` | ✅ | — | — | — |
| `app/services/peer_comparison.py` | ✅ | — | — | — |
| `app/services/feature_engineering.py` | — | ✅ | — | — |
| `app/services/ml_signals.py` | — | ✅ | — | — |
| `app/services/backtesting.py` | — | ✅ | — | — |
| `app/services/strategy_backtesting.py` | — | ✅ | — | — |
| `app/services/forecasting.py` | — | ✅ | — | — |
| `app/ml/__init__.py` | — | ✅ | — | — |
| `app/ml/logistic.py` | — | ✅ | — | — |
| `app/ml/xgboost_model.py` | — | ✅ | — | — |
| `app/ml/isolation_forest.py` | — | ✅ | — | — |
| `app/ml/lstm_model.py` | — | ✅ | — | — |
| `app/strategies/__init__.py` | ✅ | ✅ | — | — |
| `app/strategies/base.py` | — | — | — | ✅ |
| `app/strategies/registry.py` | ✅ | ✅ | — | — |
| `app/strategies/ma_crossover.py` | — | ✅ | — | — |
| `app/strategies/momentum.py` | — | ✅ | — | — |
| `app/strategies/mean_reversion.py` | — | ✅ | — | — |
| `app/utils/__init__.py` | ✅ | ✅ | — | — |
| `app/jobs/engine.py` (**NEW**) | ✅ | — | — | — |
| `app/jobs/__init__.py` (**NEW**) | ✅ | — | — | — |

> [!IMPORTANT]
> **"proxy"** means the router no longer calls the service function directly. Instead it submits a job to the compute worker via Redis and returns a `{job_id, status: "processing"}` response. The client polls `/api/jobs/{job_id}`.
>
> **"partial"** means `/research/templates` and `/research/cost-info` and `/research/peers` stay direct (fast), while `/research/backtest` and `/research/sensitivity` become job proxies.

---

# 4. Phase 0: Hardening Sprint

**Duration**: 3 days  
**Goal**: Fix critical production-safety issues. No architectural changes.  
**Branch**: `feature/hardening-sprint`

## Task List

| # | Task | File(s) | Effort | Details |
|---|------|---------|--------|---------|
| H1 | Add 10s timeout to yfinance calls | [data_pipeline.py](file:///c:/Projects/QuantScope/backend/app/services/data_pipeline.py) L42, L121 | 1h | Wrap `yf.Search()` and `yf.Ticker().history()` with `httpx.Timeout(10)` via yfinance's `session` parameter. Add try/except for `TimeoutError`. |
| H2 | Add 10s timeout to peer comparison yfinance calls | [peer_comparison.py](file:///c:/Projects/QuantScope/backend/app/services/peer_comparison.py) L246, L310 | 1h | Same pattern for `yf.Ticker().info` calls in `_enrich_peer()` and `_classify_ticker()`. |
| H3 | Add slowapi rate limiting | [main.py](file:///c:/Projects/QuantScope/backend/app/main.py) | 2h | Install `slowapi`. Rate limit: `60/minute` on POST endpoints (compute), `200/minute` on GET endpoints (data). Global `30/minute` on `/api/backtest/run` and `/api/signals/train`. |
| H4 | Restrict LSTM/GRU from validators | [signals.py](file:///c:/Projects/QuantScope/backend/app/routers/signals.py) L23, [forecast.py](file:///c:/Projects/QuantScope/backend/app/routers/forecast.py) L18 | 15m | Change pattern from `^(logistic\|xgboost\|lightgbm\|lstm\|gru)$` to `^(logistic\|xgboost\|lightgbm)$`. Change forecast from `^(prophet\|sarima\|lstm)$` to `^(prophet\|sarima)$`. |
| H5 | Pin dependency versions | [requirements.txt](file:///c:/Projects/QuantScope/backend/requirements.txt) | 1h | Run `pip freeze` in production container, pin every package to exact version. |
| H6 | Remove unused dependencies | [requirements.txt](file:///c:/Projects/QuantScope/backend/requirements.txt), [Dockerfile](file:///c:/Projects/QuantScope/backend/Dockerfile) | 1h | Remove `weasyprint`, `matplotlib`, `seaborn`, `plotly`, `kaleido`. Remove `libpango`, `libpangocairo`, `libgdk-pixbuf`, `libcairo2` from Dockerfile apt-get. **Saves ~120MB in container image.** |
| H7 | TA-Lib fail-fast at startup | [main.py](file:///c:/Projects/QuantScope/backend/app/main.py) lifespan L24 | 30m | Add `import talib; talib.RSI(np.array([1.0,2.0,3.0]), timeperiod=2)` inside lifespan. If it throws, log `CRITICAL: TA-Lib C library not installed` and exit. |
| H8 | Structured JSON logging | [main.py](file:///c:/Projects/QuantScope/backend/app/main.py) L14-L18 | 1h | Replace `logging.basicConfig()` with `python-json-logger`. Format: `{"timestamp", "level", "logger", "message", "request_id"}`. Add `requirements.txt`: `python-json-logger`. |
| H9 | HTTP cache headers | [data.py](file:///c:/Projects/QuantScope/backend/app/routers/data.py) | 30m | Add `Cache-Control: public, max-age=300` to `/data/ohlcv/{ticker}` for non-intraday periods. Add `Cache-Control: public, max-age=60` for intraday. This lets Vercel Edge and browser cache OHLCV. |
| H10 | Fix deprecated asyncio in tests | [test_strategies.py](file:///c:/Projects/QuantScope/backend/tests/test_strategies.py) L20, [test_regression.py](file:///c:/Projects/QuantScope/backend/tests/test_regression.py) L44 | 30m | Replace `asyncio.get_event_loop().run_until_complete(coro)` with `asyncio.run(coro)` or use `pytest-asyncio`. |
| H11 | Add API smoke tests | `tests/test_api.py` (**NEW**) | 1h | 5 tests using FastAPI `TestClient`: health, search, OHLCV, feature metadata, strategy templates. |

### New dependencies added in Phase 0

```
slowapi>=0.1.9
python-json-logger>=2.0.7
```

### Files deleted/trimmed in Phase 0

```diff
# requirements.txt
- weasyprint
- matplotlib
- seaborn
- plotly
- kaleido
+ slowapi>=0.1.9
+ python-json-logger>=2.0.7

# Dockerfile: remove ~4 lines of apt-get installs for rendering libs
```

---

# 5. Phase 1: Async Compute Layer

**Duration**: 1 week  
**Goal**: Move all heavy compute off the request thread. **No new containers.** Everything stays in the monolith.  
**Branch**: `feature/async-compute`  
**Prerequisite**: Phase 0 merged to `develop`

## Architecture

```
┌────────────────────────────────────────────────────┐
│                 QuantScope Monolith                 │
│                                                    │
│  POST /backtest/run                                │
│     → jobs.engine.submit_job("backtest", params)   │
│     → return {job_id, status: "processing"}        │
│                                                    │
│  GET /jobs/{job_id}                                │
│     → jobs.engine.get_result(job_id)               │
│     → return {status: "completed", result: {...}}  │
│                                                    │
│  ┌────────────────────────────────────────┐        │
│  │  Job Engine (asyncio.create_task)      │        │
│  │  - backtest jobs                       │        │
│  │  - ml_training jobs                    │        │
│  │  - forecast jobs                       │        │
│  │  - sensitivity_grid jobs               │        │
│  │  - feature_importance jobs             │        │
│  │  - pca jobs                            │        │
│  │  Timeout: 120s per job                 │        │
│  │  Max concurrent: 3                     │        │
│  │  Cleanup: 5min after completion        │        │
│  └────────────────────────────────────────┘        │
└────────────────────────────────────────────────────┘
```

## New Files

### `app/jobs/__init__.py`

Empty init.

### `app/jobs/engine.py` — Job Engine (~120 lines)

```python
"""
QuantScope — In-Process Async Job Engine

Runs heavy compute tasks via asyncio.create_task() with:
- Job ID generation (UUID4)
- Status tracking: pending → processing → completed / failed
- Result storage (in-memory dict, later Redis)
- Concurrency limit (semaphore, default 3)
- Auto-cleanup of completed jobs after 5 minutes
- Timeout enforcement (120s per job)
"""
# Key functions:
#   submit_job(job_type: str, params: dict) -> str  # returns job_id
#   get_job_status(job_id: str) -> dict              # status + result
#   _run_job(job_id: str, job_type: str, params: dict) -> None
```

### `app/routers/jobs.py` — Job Polling Router (~40 lines)

```python
"""
Job status polling endpoint.
GET /api/jobs/{job_id} → {status, result?, error?, progress?}
"""
```

## Modified Files

### Routers that become job proxies

Each compute-heavy router endpoint changes from "call service, return result" to "submit job, return job_id":

| Router | Endpoint | Before | After |
|--------|----------|--------|-------|
| [backtest.py](file:///c:/Projects/QuantScope/backend/app/routers/backtest.py) | `POST /run` | `await run_full_backtest(...)` | `job_id = submit_job("backtest", request.dict())` |
| [signals.py](file:///c:/Projects/QuantScope/backend/app/routers/signals.py) | `POST /train` | `await train_model(...)` | `job_id = submit_job("ml_train", request.dict())` |
| [signals.py](file:///c:/Projects/QuantScope/backend/app/routers/signals.py) | `POST /compare` | `await compare_models(...)` | `job_id = submit_job("ml_compare", request.dict())` |
| [forecast.py](file:///c:/Projects/QuantScope/backend/app/routers/forecast.py) | `POST /run` | `await run_forecast(...)` | `job_id = submit_job("forecast", request.dict())` |
| [research.py](file:///c:/Projects/QuantScope/backend/app/routers/research.py) | `POST /backtest` | `await run_strategy_backtest(...)` | `job_id = submit_job("strategy_backtest", request.dict())` |
| [research.py](file:///c:/Projects/QuantScope/backend/app/routers/research.py) | `POST /sensitivity` | `await run_sensitivity_grid(...)` | `job_id = submit_job("sensitivity_grid", request.dict())` |
| [features.py](file:///c:/Projects/QuantScope/backend/app/routers/features.py) | `GET /importance/{ticker}` | `compute_feature_importance(df)` | `job_id = submit_job("feature_importance", {ticker})` |
| [features.py](file:///c:/Projects/QuantScope/backend/app/routers/features.py) | `GET /pca/{ticker}` | `compute_pca(df, ...)` | `job_id = submit_job("pca", {ticker, n_components})` |

### Endpoints that stay synchronous (fast, <2s)

| Router | Endpoint | Why sync |
|--------|----------|----------|
| [data.py](file:///c:/Projects/QuantScope/backend/app/routers/data.py) | All 10 endpoints | Data fetching is <1s with cache. EDA is moderate but OK. |
| [features.py](file:///c:/Projects/QuantScope/backend/app/routers/features.py) | `POST /generate`, `GET /metadata`, `GET /correlation/{ticker}` | Feature generation is 1-2s. Correlation is fast. Metadata is instant. |
| [signals.py](file:///c:/Projects/QuantScope/backend/app/routers/signals.py) | `GET /anomalies/{ticker}` | Isolation Forest is fast (~1s) |
| [forecast.py](file:///c:/Projects/QuantScope/backend/app/routers/forecast.py) | `GET /decomposition/{ticker}` | STL decomposition is fast (<1s) |
| [research.py](file:///c:/Projects/QuantScope/backend/app/routers/research.py) | `GET /templates`, `GET /peers/{ticker}`, `GET /cost-info/{ticker}` | All fast lookups |

### `main.py` changes

```python
# Add jobs router
from app.routers import jobs
app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"])
```

### Frontend Changes

**1 new utility file**: `frontend/src/lib/useJob.ts` (~60 lines)

A React hook that replaces direct API calls with submit + poll:

```typescript
// Usage in backtest page:
// Before: const result = await runBacktest(body);
// After:  const result = await submitAndPoll('/backtest/run', body);

export async function submitAndPoll(endpoint: string, body: Record<string, unknown>) {
  // 1. Submit job
  const { data } = await api.post(endpoint, body);
  const jobId = data.job_id;
  
  // 2. Poll until done (1s interval, 120s timeout)
  while (true) {
    const status = await api.get(`/jobs/${jobId}`);
    if (status.data.status === 'completed') return status.data.result;
    if (status.data.status === 'failed') throw new Error(status.data.error);
    await new Promise(r => setTimeout(r, 1000));
  }
}
```

**Modified frontend files** (change API call pattern):

| File | Change |
|------|--------|
| [backtest/page.tsx](file:///c:/Projects/QuantScope/frontend/src/app/backtest/page.tsx) | `runBacktest(body)` → `submitAndPoll('/backtest/run', body)` |
| [signals/page.tsx](file:///c:/Projects/QuantScope/frontend/src/app/signals/page.tsx) | `trainModel(body)` → `submitAndPoll('/signals/train', body)` |
| [forecast/page.tsx](file:///c:/Projects/QuantScope/frontend/src/app/forecast/page.tsx) | `runForecast(body)` → `submitAndPoll('/forecast/run', body)` |
| [research/page.tsx](file:///c:/Projects/QuantScope/frontend/src/app/research/page.tsx) | `runStrategyBacktest(body)` → `submitAndPoll('/research/backtest', body)` |
| [features/page.tsx](file:///c:/Projects/QuantScope/frontend/src/app/features/page.tsx) | `fetchImportance(ticker)` → `submitAndPoll('/features/importance/' + ticker, {})` (GET→POST transition) |

---

# 6. Phase 2: Redis Cache + Shared Library

**Duration**: 1 week  
**Goal**: Add durable cache. Extract shared code for future service split.  
**Branch**: `feature/redis-cache`  
**Prerequisite**: Phase 1 merged

## Infrastructure

| Resource | SKU | Cost | Purpose |
|----------|-----|------|---------|
| Azure Cache for Redis | Basic C0 (250MB) | ~$16/month | Cache layer for OHLCV, features, peers, job results |

## New Files

### `app/cache/redis_client.py` (~50 lines)

```python
"""
Redis connection wrapper.
Falls back to in-memory dict if REDIS_URL not set (for local dev).
"""
import redis.asyncio as aioredis

class CacheClient:
    async def get(key: str) -> dict | None: ...
    async def set(key: str, value: dict, ttl: int = 3600): ...
    async def delete(key: str): ...
```

### `app/cache/__init__.py`

Exports `cache` singleton.

## Modified Files

| File | Change | Cache Key Pattern | TTL |
|------|--------|-------------------|-----|
| [data_pipeline.py](file:///c:/Projects/QuantScope/backend/app/services/data_pipeline.py) `fetch_ohlcv()` | Check Redis before yfinance. Cache result as JSON. | `ohlcv:{ticker}:{period}` | 1 hour (daily), 5 min (intraday) |
| [data_pipeline.py](file:///c:/Projects/QuantScope/backend/app/services/data_pipeline.py) `get_ticker_info()` | Cache `.info` dict | `ticker_info:{ticker}` | 24 hours |
| [data_pipeline.py](file:///c:/Projects/QuantScope/backend/app/services/data_pipeline.py) `search_ticker()` | Cache search results | `search:{query}` | 1 hour |
| [peer_comparison.py](file:///c:/Projects/QuantScope/backend/app/services/peer_comparison.py) | Replace `_PEER_CACHE` dict with Redis | `peers:{ticker}` | 1 hour |
| [feature_engineering.py](file:///c:/Projects/QuantScope/backend/app/services/feature_engineering.py) `generate_features_for_ticker()` | Cache generated features | `features:{ticker}:{date_hash}` | 1 hour |
| `app/jobs/engine.py` | Move job storage from dict to Redis | `job:{job_id}` | 10 minutes after completion |

### Config changes

```python
# config.py — add:
redis_url: str = Field(default="", description="Redis connection URL")
```

### New environment variable

```
REDIS_URL=rediss://quantscope-redis.redis.cache.windows.net:6380,password=...,ssl=True
```

## Shared Package Extraction

Create `backend/shared/` directory with code used by multiple future services:

```
backend/shared/
├── __init__.py
├── config.py          ← extracted from app/config.py (shared settings)
├── schemas.py         ← extracted from app/models/schemas.py
├── strategy_base.py   ← extracted from app/strategies/base.py
└── cache.py           ← the Redis client
```

This is **not a separate pip package yet** — it's a shared directory imported by both gateway and worker. It becomes a proper package only if/when you have 3+ services.

---

# 7. Phase 3: Service Extraction

**Duration**: 2-3 weeks  
**Goal**: Extract the compute worker as a separate container.  
**Branch**: `feature/service-extraction`  
**Prerequisite**: Phase 2 merged, Redis operational

## Repository Structure After Extraction

```
backend/
├── shared/                          ← Shared code (imported by both services)
│   ├── __init__.py
│   ├── config.py
│   ├── schemas.py
│   ├── strategy_base.py
│   └── cache.py
│
├── gateway/                         ← Service A: API Gateway
│   ├── Dockerfile
│   ├── requirements.txt             ← No TA-Lib, no ML deps
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  ← FastAPI app
│   │   ├── config.py                ← imports shared.config
│   │   ├── routers/
│   │   │   ├── data.py
│   │   │   ├── features.py          ← proxy to compute worker
│   │   │   ├── signals.py           ← proxy to compute worker
│   │   │   ├── backtest.py          ← proxy to compute worker
│   │   │   ├── forecast.py          ← proxy to compute worker
│   │   │   ├── research.py          ← mixed (peers=direct, backtest=proxy)
│   │   │   └── jobs.py              ← job polling
│   │   ├── services/
│   │   │   ├── data_pipeline.py     ← data fetching + EDA (stays here)
│   │   │   ├── exchange_info.py
│   │   │   └── peer_comparison.py
│   │   ├── strategies/
│   │   │   ├── base.py → imports shared.strategy_base
│   │   │   └── registry.py          ← for /templates endpoint only
│   │   └── jobs/
│   │       └── engine.py            ← Redis-based job submission
│   └── tests/
│       ├── test_api.py
│       └── test_peers.py
│
├── worker/                          ← Service B: Compute Worker
│   ├── Dockerfile                   ← Has TA-Lib, ML libs
│   ├── requirements.txt             ← Heavy deps only
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  ← Worker loop: poll Redis, execute jobs
│   │   ├── config.py
│   │   ├── handlers.py              ← Job type → handler function mapping
│   │   ├── services/
│   │   │   ├── data_pipeline.py     ← copy (reads from Redis cache)
│   │   │   ├── feature_engineering.py
│   │   │   ├── ml_signals.py
│   │   │   ├── backtesting.py
│   │   │   ├── strategy_backtesting.py
│   │   │   └── forecasting.py
│   │   ├── ml/
│   │   │   ├── logistic.py
│   │   │   ├── xgboost_model.py
│   │   │   ├── isolation_forest.py
│   │   │   └── lstm_model.py
│   │   └── strategies/
│   │       ├── base.py → imports shared.strategy_base
│   │       ├── registry.py
│   │       ├── ma_crossover.py
│   │       ├── momentum.py
│   │       └── mean_reversion.py
│   └── tests/
│       ├── test_strategies.py
│       └── test_regression.py
│
├── scheduler/                       ← Service C: Scheduler (Phase 2 only)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                  ← APScheduler cron loop
│       ├── cache_warmer.py
│       └── alerts.py                ← Phase 2 feature
│
├── docker-compose.yml               ← Updated for multi-service
└── .env.example
```

## Service B: Compute Worker — `worker/app/main.py`

```python
"""
QuantScope Compute Worker

Long-running process that:
1. Polls Redis for job submissions (BRPOP on 'quantscope:jobs' list)
2. Deserializes job params
3. Executes the compute function
4. Writes result back to Redis (SET 'job:{id}:result')
5. Updates job status

No HTTP server. No FastAPI. Just a Redis consumer loop.
"""
```

## Inter-Service Communication Protocol

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant GW as API Gateway
    participant RD as Redis
    participant CW as Compute Worker

    FE->>GW: POST /backtest/run {ticker, model_type, ...}
    GW->>GW: Validate request
    GW->>RD: LPUSH quantscope:jobs {job_id, type: "backtest", params: {...}}
    GW->>RD: SET job:{id}:status "pending"
    GW->>FE: 202 Accepted {job_id, status: "pending"}
    
    Note over CW: Worker polls continuously
    CW->>RD: BRPOP quantscope:jobs (blocking pop)
    CW->>RD: SET job:{id}:status "processing"
    CW->>CW: Execute backtest (10-30s)
    CW->>RD: SET job:{id}:result {backtest_result}
    CW->>RD: SET job:{id}:status "completed"
    
    FE->>GW: GET /jobs/{id} (poll every 1s)
    GW->>RD: GET job:{id}:status
    GW->>FE: {status: "processing"}
    
    FE->>GW: GET /jobs/{id} (poll again)
    GW->>RD: GET job:{id}:status → "completed"
    GW->>RD: GET job:{id}:result
    GW->>FE: {status: "completed", result: {...}}
```

## Dockerfiles

### Gateway Dockerfile (trimmed — no TA-Lib, no ML)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY shared/ /app/shared/
COPY gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gateway/ .
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/api/health').raise_for_status()"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Image size**: ~200MB (vs current ~800MB)

### Compute Worker Dockerfile (has TA-Lib, ML libs)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
# TA-Lib C library
RUN apt-get update && apt-get install -y --no-install-recommends build-essential wget \
    && wget -q https://github.com/TA-Lib/ta-lib/releases/download/v0.6.4/ta-lib-0.6.4-src.tar.gz \
    && tar -xzf ta-lib-0.6.4-src.tar.gz && cd ta-lib-0.6.4 \
    && ./configure --prefix=/usr && make -j$(nproc) && make install \
    && cd .. && rm -rf ta-lib-0.6.4* \
    && apt-get purge -y build-essential wget && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*
COPY shared/ /app/shared/
COPY worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY worker/ .
CMD ["python", "-m", "app.main"]
```

**Image size**: ~600MB (TA-Lib + ML libs)

## Updated docker-compose.yml

```yaml
services:
  gateway:
    build:
      context: ./backend
      dockerfile: gateway/Dockerfile
    ports:
      - "8000:8000"
    env_file: ./backend/.env
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    restart: unless-stopped

  worker:
    build:
      context: ./backend
      dockerfile: worker/Dockerfile
    env_file: ./backend/.env
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 2G

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      args:
        NEXT_PUBLIC_API_URL: http://localhost:8000/api
    ports:
      - "3000:3000"
    depends_on:
      - gateway
    restart: unless-stopped
```

---

# 8. Azure Deployment & Cost Control

## Azure Resources Per Phase

| Phase | Resource | SKU | Monthly Cost |
|-------|----------|-----|-------------|
| **Phase 0-1** | Container App (monolith) | 0.5 vCPU, 1 GB, 1 replica | ~$15-20 |
| **Phase 2** | Azure Cache for Redis | Basic C0 (250MB) | ~$16 |
| **Phase 3** | Container App (gateway) | 0.25 vCPU, 0.5 GB, min 1, max 3 | ~$8-15 |
| **Phase 3** | Container App (worker) | 1 vCPU, 2 GB, **min 0**, max 2 | ~$5-25 (usage) |
| **Phase 3** | Container App (scheduler) | 0.25 vCPU, 0.5 GB, min 0, max 1 | ~$0-5 |
| **Phase 3** | Container Registry | Basic | ~$5 |
| **All** | Azure Monitor | Free tier (first 5GB) | $0 |

### Total Cost Trajectory

| Phase | Monthly Cost |
|-------|-------------|
| Phase 0-1 (monolith + hardening) | **~$15-20** |
| Phase 2 (+ Redis) | **~$31-36** |
| Phase 3 (full SOA) | **~$48-78** |

## Critical Cost Controls

> [!CAUTION]
> These settings are **mandatory** to prevent credit burn.

| Control | Setting | Why |
|---------|---------|-----|
| **Worker scale-to-zero** | `min_replicas: 0` on Compute Worker | Worker only runs when there are jobs. Saves ~$15/month when idle. |
| **Max replicas cap** | Gateway: `max_replicas: 3`, Worker: `max_replicas: 2` | Prevents runaway scaling on traffic spike |
| **Concurrency limit** | Worker: `maxConcurrentRequests: 3` | Prevents a single worker from accepting 50 jobs and OOMing |
| **Redis memory policy** | `allkeys-lru` eviction | Prevents Redis from OOMing. Old cache entries evicted first. |
| **Container App billing alerts** | Azure Budget alert at $60/month | Email notification before credits run out |
| **Inactive revision cleanup** | Delete old revisions after deploy | Azure charges for provisioned (not running) revisions |

### Azure CLI: Cost-Safe Container App Creation

```bash
# Gateway — always running, minimal resources
az containerapp create \
  --name quantscope-gateway \
  --resource-group quantscope-rg \
  --environment quantscope-env \
  --image quantscopereg.azurecr.io/gateway:latest \
  --cpu 0.25 --memory 0.5Gi \
  --min-replicas 1 --max-replicas 3 \
  --ingress external --target-port 8000

# Worker — scale-to-zero, heavy resources
az containerapp create \
  --name quantscope-worker \
  --resource-group quantscope-rg \
  --environment quantscope-env \
  --image quantscopereg.azurecr.io/worker:latest \
  --cpu 1.0 --memory 2.0Gi \
  --min-replicas 0 --max-replicas 2 \
  --scale-rule-name redis-queue \
  --scale-rule-type redis \
  --scale-rule-metadata "listName=quantscope:jobs" "listLength=1" \
  --scale-rule-auth "connection=redis-connection-string"
```

> [!TIP]
> The `--scale-rule-type redis` with `listLength=1` means: spin up a worker instance whenever there's at least 1 job in the Redis queue. When the queue is empty, scale back to 0. This is the most cost-efficient pattern for burst compute.

---

# 9. Testing Strategy

| Phase | Test Type | What | How |
|-------|----------|------|-----|
| **Phase 0** | Unit | API smoke tests | `pytest tests/test_api.py` — FastAPI TestClient |
| **Phase 0** | Unit | Existing 28 tests still pass | `pytest -m "not unstable"` |
| **Phase 1** | Integration | Job submit → poll → result cycle | New `tests/test_jobs.py`: submit a feature_importance job, poll until done, verify result shape |
| **Phase 1** | E2E | Frontend backtest flow with polling | Manual: click Run Backtest, observe polling spinner, verify result renders |
| **Phase 2** | Integration | Redis cache hit/miss | New `tests/test_cache.py`: fetch OHLCV, verify Redis key exists, fetch again, verify cache hit |
| **Phase 2** | Load | 10 concurrent users | `locust` or `ab`: 10 concurrent backtest requests should queue, not crash |
| **Phase 3** | Contract | Gateway ↔ Worker via Redis | New `tests/test_worker_contract.py`: push job to Redis, start worker, verify result written |
| **Phase 3** | Canary | Route 10% traffic to SOA, 90% to monolith | Azure Container Apps traffic splitting |
| **Phase 3** | Smoke | Full stack after extraction | Hit every endpoint, verify same responses as monolith |

### Deploy Gate

```bash
# Must pass before any deploy:
pytest -m "not unstable" --tb=short -q
# Expected: 28+ tests passed (grows with new test files)
```

---

# 10. Rollback Strategy

| Phase | Rollback Mechanism | Time to Rollback |
|-------|-------------------|-----------------|
| **Phase 0** | `git revert` the hardening PR. Redeploy previous container image from ACR. | 5 minutes |
| **Phase 1** | **Feature flag**: Set `ASYNC_COMPUTE=false` in env vars. All routers fall back to synchronous calls (original code paths preserved behind `if` checks). No redeploy needed — just env var change. | 1 minute |
| **Phase 2** | Redis unavailable → automatic fallback to in-memory cache. `CacheClient` has built-in fallback. | Automatic (0 minutes) |
| **Phase 3** | Keep monolith container image in ACR. If SOA fails, redeploy monolith + set `ASYNC_COMPUTE=false`. Route all traffic to monolith. | 5 minutes |

### Phase 1 Feature Flag Implementation

```python
# In each compute router:
if settings.async_compute:
    job_id = submit_job("backtest", request.dict())
    return {"job_id": job_id, "status": "pending"}
else:
    # Original synchronous path (preserved for rollback)
    result = await run_full_backtest(...)
    return result
```

```python
# config.py — add:
async_compute: bool = Field(default=True, description="Enable async job processing")
```

---

# 11. Branch Strategy

```
main (production — auto-deploys to Azure)
│
├── develop (integration branch)
│   │
│   ├── feature/hardening-sprint      ← Phase 0 (PR → develop)
│   │
│   ├── feature/async-compute         ← Phase 1 (PR → develop)
│   │
│   ├── feature/redis-cache           ← Phase 2 (PR → develop)
│   │
│   └── feature/service-extraction    ← Phase 3 (PR → develop)
│
├── release/v1.1.0                    ← Phase 0+1 release (develop → release → main)
│
├── release/v1.2.0                    ← Phase 2 release
│
└── release/v2.0.0                    ← Phase 3 release (SOA)
```

**Rules**:
- `main` is always deployable. Every merge triggers CI/CD.
- `develop` is the integration branch. All feature branches merge here via PR.
- Release branches are cut from `develop` when a phase is complete.
- Hotfixes branch from `main`, merge back to both `main` and `develop`.
- Each phase is a separate PR with its own review cycle.

---

# 12. Immediate Next 10 Tasks

| # | Task | Phase | Effort | Deliverable |
|---|------|-------|--------|-------------|
| 1 | Add 10s timeout to all yfinance calls | Phase 0 | 2h | Modified `data_pipeline.py` + `peer_comparison.py` |
| 2 | Add `slowapi` rate limiting to `main.py` | Phase 0 | 2h | Modified `main.py` + new dep |
| 3 | Restrict LSTM/GRU from API validators | Phase 0 | 15m | Modified `signals.py` + `forecast.py` |
| 4 | Pin all dependency versions | Phase 0 | 1h | Updated `requirements.txt` |
| 5 | Remove weasyprint/matplotlib/seaborn/plotly/kaleido from deps + Dockerfile | Phase 0 | 1h | Trimmed `requirements.txt` + `Dockerfile` |
| 6 | Add TA-Lib fail-fast check in startup lifespan | Phase 0 | 30m | Modified `main.py` |
| 7 | Add structured JSON logging | Phase 0 | 1h | Modified `main.py` + new dep |
| 8 | Add HTTP cache headers for OHLCV | Phase 0 | 30m | Modified `data.py` |
| 9 | Fix deprecated `asyncio.get_event_loop()` in tests | Phase 0 | 30m | Modified test files |
| 10 | Write 5 API smoke tests | Phase 0 | 1h | New `tests/test_api.py` |

---

# 13. Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **yfinance rate-limits or blocks Azure IP** | Medium | High — all data stops | Phase 0: add timeouts + circuit breaker. Phase 2: Redis cache serves stale data during outages. |
| **Redis OOM on Basic C0 (250MB)** | Low | Medium — cache eviction | Set `allkeys-lru` eviction policy. Monitor memory usage. Upgrade to C1 ($32/mo) if needed. |
| **Worker scale-to-zero cold start latency** | Medium | Low — first job takes ~10s extra | Acceptable for compute jobs that already take 10-30s. Users see "processing" status. |
| **Premature Phase 3 extraction** | Low (controlled) | Medium — unnecessary complexity | Don't start Phase 3 until Phase 2 is stable and you have evidence the monolith can't handle load. |
| **Breaking frontend during async migration** | Medium | High — broken UX | Phase 1 feature flag lets you toggle back to sync instantly. Test polling flow thoroughly before removing sync path. |
| **Redis connection failure in production** | Low | Medium — degraded performance | `CacheClient` auto-falls back to in-memory dict. No hard dependency on Redis for core functionality. |
| **Azure credit exhaustion** | Medium | High — service goes down | Budget alert at $60/mo. Worker scale-to-zero. Max replica caps. Weekly cost review. |

> [!IMPORTANT]
> **The single biggest risk is doing Phase 3 too early.** Phases 0-2 give you 90% of the reliability and performance benefits of SOA without any of the operational complexity of multiple containers. Only extract services when you have concrete evidence (metrics, not feelings) that the monolith is the bottleneck.
