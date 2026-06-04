"""
Dynamic peer comparison tests.

Validates screener-based peer resolution, exchange code mapping,
market cap proximity filtering, cache behaviour, and response shape.
"""

import asyncio
import pytest


def _run(coro):
    """Run an async coroutine in a fresh event loop."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class TestPeerResolution:
    """Peer resolution must return well-formed responses for any ticker."""

    def test_resolve_returns_well_formed_response(self):
        """Response must contain all required keys."""
        from app.services.peer_comparison import resolve_peers

        result = _run(resolve_peers("AAPL"))
        assert "ticker" in result
        assert "sector" in result
        assert "industry" in result
        assert "exchange_code" in result
        assert "sector_peers" in result
        assert "global_comparables" in result
        assert "sector_benchmark" in result
        assert isinstance(result["sector_peers"], list)
        assert isinstance(result["global_comparables"], list)

    def test_us_ticker_returns_us_peers(self):
        """A US ticker must get peers on US exchanges, not foreign."""
        from app.services.peer_comparison import resolve_peers

        result = _run(resolve_peers("AAPL"))
        for peer in result["sector_peers"]:
            ticker = peer.get("ticker", "")
            if "." in ticker:
                suffix = "." + ticker.split(".")[-1]
                assert suffix not in (".NS", ".BO", ".L", ".T"), (
                    f"US query returned non-US peer: {ticker}"
                )

    def test_indian_ticker_returns_indian_peers(self):
        """An NSE ticker must get peers on NSE, not BSE or foreign."""
        from app.services.peer_comparison import resolve_peers

        result = _run(resolve_peers("RELIANCE.NS"))
        for peer in result["sector_peers"]:
            assert peer["ticker"].endswith(".NS"), (
                f"NSE query returned non-NSE peer: {peer['ticker']}"
            )

    def test_queried_ticker_metrics_has_new_fields(self):
        """Response must include P/B, ROE, and D/E alongside P/E."""
        from app.services.peer_comparison import resolve_peers

        result = _run(resolve_peers("AAPL"))
        metrics = result["queried_ticker_metrics"]
        assert "pe_ratio" in metrics
        assert "pb_ratio" in metrics
        assert "roe_pct" in metrics
        assert "debt_to_equity" in metrics
        assert "analyst_rating" in metrics

    def test_ns_bo_mirror_excluded_from_global(self):
        """RELIANCE.BO must not appear as global comparable for RELIANCE.NS."""
        from app.services.peer_comparison import resolve_peers, _PEER_CACHE
        _PEER_CACHE.clear()

        result = _run(resolve_peers("RELIANCE.NS"))
        global_tickers = [p["ticker"] for p in result["global_comparables"]]
        assert "RELIANCE.BO" not in global_tickers, (
            "NS/BO mirror appeared in global comparables"
        )


class TestExchangeCodeMapping:
    """Verify suffix → screener code mapping is correct."""

    def test_ns_suffix_maps_to_nsi(self):
        from app.services.peer_comparison import SUFFIX_TO_SCREENER_CODES
        assert SUFFIX_TO_SCREENER_CODES[".NS"] == ["NSI"]

    def test_bo_suffix_maps_to_bse(self):
        from app.services.peer_comparison import SUFFIX_TO_SCREENER_CODES
        assert SUFFIX_TO_SCREENER_CODES[".BO"] == ["BSE"]

    def test_us_has_all_six_exchanges(self):
        from app.services.peer_comparison import SUFFIX_TO_SCREENER_CODES
        us_codes = SUFFIX_TO_SCREENER_CODES[""]
        assert "NMS" in us_codes
        assert "NYQ" in us_codes
        assert "NGM" in us_codes
        assert "NCM" in us_codes
        assert "ASE" in us_codes
        assert "PCX" in us_codes
        assert len(us_codes) == 6

    def test_london_maps_to_lse_and_iob(self):
        from app.services.peer_comparison import SUFFIX_TO_SCREENER_CODES
        assert SUFFIX_TO_SCREENER_CODES[".L"] == ["LSE", "IOB"]

    def test_display_code_mapping(self):
        from app.services.peer_comparison import SUFFIX_TO_DISPLAY_CODE
        assert SUFFIX_TO_DISPLAY_CODE[""] == "US"
        assert SUFFIX_TO_DISPLAY_CODE[".NS"] == "NS"
        assert SUFFIX_TO_DISPLAY_CODE[".BO"] == "BO"
        assert SUFFIX_TO_DISPLAY_CODE[".T"] == "T"


class TestCache:
    """In-memory cache must work correctly."""

    def test_cache_hit_returns_same_result(self):
        from app.services.peer_comparison import resolve_peers, _PEER_CACHE
        _PEER_CACHE.clear()

        result1 = _run(resolve_peers("AAPL"))
        result2 = _run(resolve_peers("AAPL"))
        assert result1["ticker"] == result2["ticker"]
        assert result1["sector"] == result2["sector"]

    def test_cache_eviction_on_clear(self):
        from app.services.peer_comparison import _PEER_CACHE, _cache_get
        _PEER_CACHE.clear()
        assert _cache_get("NONEXISTENT") is None


class TestGracefulFailure:
    """Peer resolution must not crash on unknown or missing tickers."""

    def test_unknown_ticker_returns_empty(self):
        """A ticker with no sector should return empty gracefully."""
        from app.services.peer_comparison import resolve_peers, _PEER_CACHE
        _PEER_CACHE.clear()

        result = _run(resolve_peers("ZZZZZZINVALID12345"))
        assert result["sector_peers"] == []
        assert result["global_comparables"] == []
        # Should have a note explaining why
        assert result.get("note") or result.get("sector") is None
