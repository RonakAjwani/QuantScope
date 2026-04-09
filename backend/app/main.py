"""
QuantScope — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# ── Create App ──
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ML-powered financial data science platform",
)

# ── CORS (allow Next.js frontend) ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health Check ──
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
    }


# ── Register Routers ──
from app.routers import data
app.include_router(data.router, prefix="/api/data", tags=["Data Pipeline"])

# All module routers
from app.routers import features, signals, backtest, forecast
app.include_router(features.router, prefix="/api/features", tags=["Feature Engineering"])
app.include_router(signals.router, prefix="/api/signals", tags=["ML Signals"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["Backtesting"])
app.include_router(forecast.router, prefix="/api/forecast", tags=["Forecasting"])
