"""
QuantScope — Momentum / Trend-Following Strategy Template

Long-only strategy that enters when a lagged-return feature exceeds
a configurable threshold.  Uses existing return columns from the
feature engineering layer.
"""

import numpy as np
import pandas as pd

from app.strategies.base import StrategyTemplate, StrategyPreset


class MomentumStrategy(StrategyTemplate):
    name = "Momentum"
    description = (
        "Enters a long position when recent price momentum exceeds "
        "a percentage threshold, and stays flat otherwise. Uses "
        "pre-computed lagged return and rate-of-change features."
    )
    category = "Momentum"

    presets = [
        StrategyPreset(
            id="momentum_10d",
            label="10-Day Momentum",
            feature_column="return_10d",
            default_params={"entry_threshold": 1.0},
            param_grid={"entry_threshold": [0.5, 1.0, 2.0]},
        ),
        StrategyPreset(
            id="momentum_20d",
            label="20-Day Momentum",
            feature_column="return_20d",
            default_params={"entry_threshold": 1.0},
            param_grid={"entry_threshold": [0.5, 1.0, 2.0]},
        ),
        StrategyPreset(
            id="roc_10",
            label="Rate of Change (10-Day)",
            feature_column="roc_10",
            default_params={"entry_threshold": 1.0},
            param_grid={"entry_threshold": [0.5, 1.0, 2.0]},
        ),
    ]

    def generate_signals(
        self,
        df: pd.DataFrame,
        preset_id: str,
        params: dict,
    ) -> np.ndarray:
        preset = self.get_preset(preset_id)
        col = preset.feature_column
        threshold = float(params.get("entry_threshold", preset.default_params["entry_threshold"]))

        if col not in df.columns:
            raise ValueError(
                f"Feature column '{col}' not found in DataFrame. "
                f"Ensure feature engineering has been run."
            )

        values = df[col].values.copy()
        values = np.nan_to_num(values, nan=0.0)

        # Long when return exceeds threshold, flat otherwise
        signals = np.where(values > threshold, 2, 1).astype(int)
        return signals
