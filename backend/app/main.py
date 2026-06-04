"""
QuantScope — FastAPI Application Entry Point
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# ── Logging ──
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("quantscope")


# ── Lifespan ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("─" * 50)
    logger.info("%s v%s starting", settings.app_name, settings.app_version)
    logger.info("  debug     = %s", settings.debug)
    logger.info("  log_level = %s", settings.log_level)
    logger.info("  origins   = %s", settings.cors_origins)
    logger.info("─" * 50)
    yield


# ── Create App ──
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Research-grade stock analysis workstation",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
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

from app.routers import features, signals, backtest, forecast, research
app.include_router(features.router, prefix="/api/features", tags=["Feature Engineering"])
app.include_router(signals.router, prefix="/api/signals", tags=["ML Signals"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["Backtesting"])
app.include_router(forecast.router, prefix="/api/forecast", tags=["Forecasting"])
app.include_router(research.router, prefix="/api/research", tags=["Research Workspace"])
