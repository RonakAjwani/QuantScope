"""
QuantScope — Strategy Template Base Class

All Phase 1 strategies are long-only.
Signal values:  2 = long position,  1 = flat (no position).
Signal 0 (short) is NEVER emitted in Phase 1.
"""

from abc import ABC, abstractmethod
from typing import Any

import numpy as np
import pandas as pd
from pydantic import BaseModel


class StrategyPreset(BaseModel):
    """A named configuration that maps to an existing feature column."""

    id: str
    label: str
    feature_column: str
    default_params: dict[str, Any]
    param_grid: dict[str, list[Any]]  # max 3 values per param, max 9 combos total


class StrategyTemplate(ABC):
    """
    Abstract base for rule-based, long-only strategies.

    Subclasses must implement ``generate_signals`` and define ``presets``.
    """

    name: str
    description: str
    category: str  # "Trend" | "Momentum" | "Mean Reversion"
    position_type: str = "long_only"

    presets: list[StrategyPreset]

    # ── public interface ──

    @abstractmethod
    def generate_signals(
        self,
        df: pd.DataFrame,
        preset_id: str,
        params: dict,
    ) -> np.ndarray:
        """
        Produce a signal array aligned to *df*.

        Returns
        -------
        np.ndarray of int  — only values 1 (flat) and 2 (long).
        """
        ...

    def get_preset(self, preset_id: str) -> StrategyPreset:
        """Look up a preset by id, or raise ValueError."""
        for p in self.presets:
            if p.id == preset_id:
                return p
        valid = [p.id for p in self.presets]
        raise ValueError(
            f"Unknown preset '{preset_id}' for {self.name}. "
            f"Valid presets: {valid}"
        )

    def get_parameter_grid(self, preset_id: str) -> list[dict]:
        """
        Build the full parameter grid for a single preset.

        Returns at most 9 combinations (3 values × 3 values).
        """
        preset = self.get_preset(preset_id)
        grid = preset.param_grid

        if not grid:
            return [preset.default_params.copy()]

        keys = list(grid.keys())

        if len(keys) == 1:
            return [{keys[0]: v} for v in grid[keys[0]][:3]]

        if len(keys) >= 2:
            combos: list[dict] = []
            for v0 in grid[keys[0]][:3]:
                for v1 in grid[keys[1]][:3]:
                    combo = {keys[0]: v0, keys[1]: v1}
                    # carry forward any remaining defaults
                    for k in keys[2:]:
                        combo[k] = preset.default_params.get(k)
                    combos.append(combo)
            return combos[:9]

        return [preset.default_params.copy()]

    def to_dict(self, registry_id: str | None = None) -> dict:
        """Serialise the template for the ``/templates`` API endpoint."""
        return {
            "id": registry_id or type(self).__name__,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "position_type": self.position_type,
            "presets": [p.model_dump() for p in self.presets],
        }
