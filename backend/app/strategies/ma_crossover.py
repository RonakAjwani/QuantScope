"""
QuantScope — MA Crossover Strategy Template

Long-only trend-following strategy using preset moving-average crossover
signals from the feature engineering layer.  No new SMA columns are
computed — each preset maps directly to an existing feature column.
"""

import numpy as np
import pandas as pd

from app.strategies.base import StrategyTemplate, StrategyPreset


class MACrossoverStrategy(StrategyTemplate):
    name = "MA Crossover"
    description = (
        "Trend-following strategy that enters a long position when a "
        "moving-average crossover signal turns bullish, and stays flat "
        "otherwise. Uses pre-computed crossover features — no new MAs "
        "are calculated."
    )
    category = "Trend"

    presets = [
        StrategyPreset(
            id="golden_cross",
            label="SMA 50 / 200 (Golden Cross)",
            feature_column="golden_cross_zone",
            default_params={"buy_threshold": 0.5},
            param_grid={"buy_threshold": [0.0, 0.5, 1.0]},
        ),
        StrategyPreset(
            id="ema_ribbon",
            label="EMA 8 / 21 / 55 Ribbon",
            feature_column="ema_ribbon",
            default_params={"buy_threshold": 0.5},
            param_grid={"buy_threshold": [0.0, 0.5, 1.0]},
        ),
        StrategyPreset(
            id="ema20_sma50",
            label="EMA 20 / SMA 50",
            feature_column="ema20_vs_sma50",
            default_params={"buy_threshold": 0.0},
            param_grid={"buy_threshold": [-0.5, 0.0, 0.5]},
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
        threshold = float(params.get("buy_threshold", preset.default_params["buy_threshold"]))

        if col not in df.columns:
            raise ValueError(
                f"Feature column '{col}' not found in DataFrame. "
                f"Ensure feature engineering has been run."
            )

        values = df[col].values.copy()
        values = np.nan_to_num(values, nan=0.0)

        signals = np.where(values > threshold, 2, 1).astype(int)
        return signals
