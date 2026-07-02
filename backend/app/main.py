"""
QuantScope — FastAPI Application Entry Point
"""

import logging
import sys
from contextlib import asynccontextmanager

import numpy as np
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.limiter import limiter

# ── Structured JSON Logging ──
try:
    from pythonjsonlogger import json as jsonlogger

    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logging.root.handlers = [handler]
    logging.root.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
except ImportError:
    # Fallback to basic logging if python-json-logger not installed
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

    # ── TA-Lib fail-fast check ──
    try:
        import talib
        talib.RSI(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), timeperiod=2)
        logger.info("  ta-lib    = OK")
    except Exception as e:
        logger.critical(
            "TA-Lib C library not installed or broken: %s. "
            "Feature engineering will fail. Shutting down.", e
        )
        sys.exit(1)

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

# ── Rate Limiting ──
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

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
