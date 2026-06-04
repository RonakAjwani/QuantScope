"""
QuantScope — Strategy Template Registry

Central lookup for all available strategy templates.
"""

from app.strategies.base import StrategyTemplate
from app.strategies.ma_crossover import MACrossoverStrategy
from app.strategies.momentum import MomentumStrategy
from app.strategies.mean_reversion import MeanReversionStrategy


STRATEGY_REGISTRY: dict[str, StrategyTemplate] = {
    "ma_crossover": MACrossoverStrategy(),
    "momentum": MomentumStrategy(),
    "mean_reversion": MeanReversionStrategy(),
}


def get_strategy(template_id: str) -> StrategyTemplate:
    """Return a strategy instance by its registry id."""
    if template_id not in STRATEGY_REGISTRY:
        valid = list(STRATEGY_REGISTRY.keys())
        raise ValueError(
            f"Unknown strategy template '{template_id}'. "
            f"Available: {valid}"
        )
    return STRATEGY_REGISTRY[template_id]


def list_strategies() -> list[dict]:
    """Return serialised metadata for all registered strategies."""
    return [
        strategy.to_dict(registry_id=sid)
        for sid, strategy in STRATEGY_REGISTRY.items()
    ]
