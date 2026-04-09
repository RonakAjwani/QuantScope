"""
QuantScope — ML Signals API Router
Endpoints for model training, prediction, evaluation, and comparison.
"""

import traceback
import logging

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from pydantic import BaseModel, Field

from app.services.ml_signals import train_model, detect_anomalies, compare_models

logger = logging.getLogger(__name__)


router = APIRouter()


class TrainRequest(BaseModel):
    ticker: str
    model_type: str = Field(default="xgboost", pattern="^(logistic|xgboost|lightgbm|lstm|gru)$")
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    forward_days: int = Field(default=5, ge=1, le=30)
    buy_threshold: float = Field(default=0.01, ge=0.001, le=0.1)
    sell_threshold: float = Field(default=-0.01, le=-0.001, ge=-0.1)
    train_ratio: float = Field(default=0.7, ge=0.5, le=0.9)


class CompareRequest(BaseModel):
    ticker: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    model_types: list[str] = Field(default=["logistic", "xgboost", "lightgbm"])
    forward_days: int = Field(default=5, ge=1, le=30)
    buy_threshold: float = Field(default=0.01)
    sell_threshold: float = Field(default=-0.01)


# ─────────────────────────────────────────────
# TRAINING & PREDICTION
# ─────────────────────────────────────────────

@router.post("/train")
async def api_train_model(request: TrainRequest):
    """Train a selected ML model and return metrics + predictions."""
    try:
        result = await train_model(
            ticker=request.ticker,
            model_type=request.model_type,
            start_date=request.start_date,
            end_date=request.end_date,
            forward_days=request.forward_days,
            buy_threshold=request.buy_threshold,
            sell_threshold=request.sell_threshold,
            train_ratio=request.train_ratio,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Training failed for {request.ticker}: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


# ─────────────────────────────────────────────
# MODEL COMPARISON
# ─────────────────────────────────────────────

@router.post("/compare")
async def api_compare_models(request: CompareRequest):
    """Train and compare multiple models on the same data."""
    try:
        result = await compare_models(
            ticker=request.ticker,
            start_date=request.start_date,
            end_date=request.end_date,
            model_types=request.model_types,
            forward_days=request.forward_days,
            buy_threshold=request.buy_threshold,
            sell_threshold=request.sell_threshold,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


# ─────────────────────────────────────────────
# ANOMALY DETECTION
# ─────────────────────────────────────────────

@router.get("/anomalies/{ticker}")
async def api_anomalies(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    contamination: float = Query(default=0.05, ge=0.01, le=0.3),
):
    """Detect market anomalies using Isolation Forest."""
    try:
        result = await detect_anomalies(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            contamination=contamination,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Anomaly detection failed: {str(e)}")
