"""
QuantScope — Mean Reversion Strategy Template

Long-only strategy that enters when price is sufficiently oversold
(below a deviation threshold from a moving average or Bollinger Band).
No shorting of overbought conditions in Phase 1.
"""

import numpy as np
import pandas as pd

from app.strategies.base import StrategyTemplate, StrategyPreset


class MeanReversionStrategy(StrategyTemplate):
    name = "Mean Reversion"
    description = (
        "Enters a long position when price drops below a moving "
        "average or Bollinger Band by more than a configurable "
        "deviation threshold (oversold). Stays flat otherwise. "
        "No shorting of overbought conditions."
    )
    category = "Mean Reversion"

    presets = [
        StrategyPreset(
            id="ema20_reversion",
            label="Price vs EMA 20",
            feature_column="price_vs_ema20",
            default_params={"deviation_threshold": 2.5},
            param_grid={"deviation_threshold": [1.5, 2.5, 4.0]},
        ),
        StrategyPreset(
            id="bollinger_reversion",
            label="Bollinger %B",
            feature_column="bb_pct_b",
            default_params={"deviation_threshold": 0.2},
            param_grid={"deviation_threshold": [0.1, 0.2, 0.3]},
        ),
        StrategyPreset(
            id="sma50_reversion",
            label="Price vs SMA 50",
            feature_column="price_vs_sma50",
            default_params={"deviation_threshold": 4.0},
            param_grid={"deviation_threshold": [2.0, 4.0, 6.0]},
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
        threshold = float(
            params.get("deviation_threshold", preset.default_params["deviation_threshold"])
        )

        if col not in df.columns:
            raise ValueError(
                f"Feature column '{col}' not found in DataFrame. "
                f"Ensure feature engineering has been run."
            )

        values = df[col].values.copy()
        values = np.nan_to_num(values, nan=0.0)

        if col == "bb_pct_b":
            # Bollinger %B: 0 = at lower band, 1 = at upper band.
            # Buy when %B is below the threshold (oversold near lower band).
            signals = np.where(values < threshold, 2, 1).astype(int)
        else:
            # price_vs_ema20 / price_vs_sma50 are % deviation from MA.
            # Negative values mean price is below the MA (oversold).
            # Buy when deviation is more negative than -threshold.
            signals = np.where(values < -threshold, 2, 1).astype(int)

        return signals
