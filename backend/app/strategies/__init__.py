"""
QuantScope — Strategy Template Engine
Rule-based, long-only strategy templates for the Research Workspace.
"""

from app.strategies.base import StrategyTemplate, StrategyPreset
from app.strategies.registry import get_strategy, list_strategies

__all__ = [
    "StrategyTemplate",
    "StrategyPreset",
    "get_strategy",
    "list_strategies",
]
