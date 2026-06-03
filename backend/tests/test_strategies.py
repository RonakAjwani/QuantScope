"""
Phase 1 strategy engine tests.

Validates signal validity (long-only), length matching, sensitivity grid
capping, and transaction cost warning thresholds.
"""

import pytest
import numpy as np


# ─── Fixtures ───

@pytest.fixture(scope="session")
def features_df():
    """Generate features for AAPL (cached for session to avoid repeated API calls)."""
    import asyncio
    from app.services.feature_engineering import generate_features_for_ticker

    return asyncio.get_event_loop().run_until_complete(
        generate_features_for_ticker("AAPL")
    )


# ─── Signal Validity ───

class TestSignalValidity:
    """Every template x preset must produce valid long-only signals."""

    @pytest.mark.parametrize("template_id", ["ma_crossover", "momentum", "mean_reversion"])
    def test_signals_are_valid_values(self, features_df, template_id):
        """Signals must only contain 1 (flat) or 2 (long). Never 0 (short)."""
        from app.strategies.registry import get_strategy

        strategy = get_strategy(template_id)
        for preset in strategy.presets:
            signals = strategy.generate_signals(features_df, preset.id, preset.default_params)
            unique = set(np.unique(signals))
            assert unique.issubset({1, 2}), (
                f"{template_id}/{preset.id} emitted invalid signals: {unique}. "
                f"Phase 1 is long-only: only 1 (flat) and 2 (long) are allowed."
            )

    @pytest.mark.parametrize("template_id", ["ma_crossover", "momentum", "mean_reversion"])
    def test_signal_length_matches_input(self, features_df, template_id):
        """Signal array must be same length as input DataFrame."""
        from app.strategies.registry import get_strategy

        strategy = get_strategy(template_id)
        for preset in strategy.presets:
            signals = strategy.generate_signals(features_df, preset.id, preset.default_params)
            assert len(signals) == len(features_df), (
                f"{template_id}/{preset.id}: got {len(signals)} signals for {len(features_df)} rows"
            )

    @pytest.mark.parametrize("template_id", ["ma_crossover", "momentum", "mean_reversion"])
    def test_signals_contain_at_least_some_longs(self, features_df, template_id):
        """Sanity check: strategy should enter at least one long position on 5y of AAPL."""
        from app.strategies.registry import get_strategy

        strategy = get_strategy(template_id)
        for preset in strategy.presets:
            signals = strategy.generate_signals(features_df, preset.id, preset.default_params)
            assert 2 in signals, (
                f"{template_id}/{preset.id} never entered a position on 5 years of AAPL data"
            )


# ─── Sensitivity Grid ───

class TestSensitivityGrid:
    """Grid must respect the 9-combination cap and stay within a single preset."""

    @pytest.mark.parametrize("template_id", ["ma_crossover", "momentum", "mean_reversion"])
    def test_grid_capped_at_nine(self, template_id):
        """Parameter grid must not exceed 9 combinations."""
        from app.strategies.registry import get_strategy

        strategy = get_strategy(template_id)
        for preset in strategy.presets:
            grid = strategy.get_parameter_grid(preset.id)
            assert len(grid) <= 9, (
                f"{template_id}/{preset.id} grid has {len(grid)} combos, max is 9"
            )

    def test_grid_does_not_mix_presets(self):
        """Calling get_parameter_grid with one preset_id must not reference other presets."""
        from app.strategies.registry import get_strategy

        strategy = get_strategy("ma_crossover")
        grid = strategy.get_parameter_grid("golden_cross")
        for entry in grid:
            assert "preset_id" not in entry, (
                "Grid entries should not contain preset_id — grid runs within a single preset"
            )


# ─── Transaction Cost Warning ───

class TestTransactionCostWarning:
    """Cost drag warning fires when costs exceed 30% of gross return."""

    def test_warning_fires_above_threshold(self):
        """When total_cost_drag_pct > 30, cost_warning must be True."""
        from app.services.strategy_backtesting import apply_transaction_costs

        # Simulate a backtest with known returns and many trades
        mock_result = {
            "total_return_pct": 10.0,
            "equity_curve": {"strategy": [100000 + i * 10 for i in range(100)]},
        }
        # Create signals that change every bar (many trades -> high cost drag)
        signals = np.array([1, 2] * 50)  # alternates every bar

        cost_analysis = apply_transaction_costs(mock_result, signals, cost_pct=2.0)
        # With 99 position changes at 2% each, cost drag should be very high
        assert cost_analysis["cost_warning"] == True  # noqa: E712  (np.bool_ vs bool)

    def test_no_warning_below_threshold(self):
        """When total_cost_drag_pct <= 30, cost_warning must be False."""
        from app.services.strategy_backtesting import apply_transaction_costs

        mock_result = {
            "total_return_pct": 50.0,
            "equity_curve": {"strategy": list(range(100000, 150001, 500))},
        }
        # Only one trade -> minimal cost drag
        signals = np.array([1] * 5 + [2] * 96)  # single entry, no exit

        cost_analysis = apply_transaction_costs(mock_result, signals, cost_pct=0.1)
        assert cost_analysis["cost_warning"] == False  # noqa: E712  (np.bool_ vs bool)
