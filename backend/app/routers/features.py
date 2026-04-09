"""
QuantScope — Feature Engineering API Router
Endpoints for generating indicators, correlation, importance, and PCA.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.services.feature_engineering import (
    generate_features_for_ticker,
    get_feature_columns,
    get_feature_metadata,
    compute_correlation_matrix,
    compute_feature_importance,
    compute_pca,
)

router = APIRouter()


# ─────────────────────────────────────────────
# FEATURE GENERATION
# ─────────────────────────────────────────────

@router.post("/generate")
async def api_generate_features(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Generate all TA-Lib features for a ticker."""
    try:
        df = await generate_features_for_ticker(ticker, start_date, end_date)
        feature_cols = get_feature_columns(df)

        # Build response with feature values
        features_data = {}
        for col in feature_cols:
            features_data[col] = [
                round(float(v), 6) if not (v != v) else None  # NaN check
                for v in df[col].values
            ]

        return {
            "ticker": ticker,
            "total_rows": int(len(df)),
            "num_features": len(feature_cols),
            "feature_columns": feature_cols,
            "dates": [str(d.date()) for d in df.index],
            "ohlcv": {
                "open": [round(float(v), 4) for v in df["open"]],
                "high": [round(float(v), 4) for v in df["high"]],
                "low": [round(float(v), 4) for v in df["low"]],
                "close": [round(float(v), 4) for v in df["close"]],
                "volume": [round(float(v), 2) for v in df["volume"]],
            },
            "features": features_data,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature generation failed: {str(e)}")


@router.get("/metadata")
async def api_feature_metadata():
    """Get metadata about all available features."""
    return {
        "features": get_feature_metadata(),
        "total": len(get_feature_metadata()),
    }


# ─────────────────────────────────────────────
# CORRELATION MATRIX
# ─────────────────────────────────────────────

@router.get("/correlation/{ticker}")
async def api_correlation(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    method: str = Query(default="pearson", pattern="^(pearson|spearman|kendall)$"),
):
    """Compute feature correlation matrix."""
    try:
        df = await generate_features_for_ticker(ticker, start_date, end_date)
        result = compute_correlation_matrix(df, method=method)
        return {"ticker": ticker, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Correlation failed: {str(e)}")


# ─────────────────────────────────────────────
# FEATURE IMPORTANCE
# ─────────────────────────────────────────────

@router.get("/importance/{ticker}")
async def api_feature_importance(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Compute feature importance using Random Forest and XGBoost."""
    try:
        df = await generate_features_for_ticker(ticker, start_date, end_date)
        result = compute_feature_importance(df)
        return {"ticker": ticker, **result}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        raise HTTPException(
            status_code=500,
            detail=f"Feature importance failed: {str(e)}\n{traceback.format_exc()}"
        )


# ─────────────────────────────────────────────
# PCA
# ─────────────────────────────────────────────

@router.get("/pca/{ticker}")
async def api_pca(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    n_components: int = Query(default=5, ge=2, le=20),
):
    """Perform PCA on the feature space."""
    try:
        df = await generate_features_for_ticker(ticker, start_date, end_date)
        result = compute_pca(df, n_components=n_components)
        return {"ticker": ticker, **result}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        raise HTTPException(
            status_code=500,
            detail=f"PCA failed: {str(e)}\n{traceback.format_exc()}"
        )
