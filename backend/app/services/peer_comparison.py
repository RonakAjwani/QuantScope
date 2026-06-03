"""
QuantScope — Dynamic Peer Comparison Engine

Screener-based peer resolution using ``yfinance.screener`` for real-time
peer discovery.  Works for **any listed ticker** on any major exchange —
no pre-seeded peers_map.json required.

Architecture:
    1. Classify ticker → sector, industry, market cap via yf.Ticker().info
    2. Discover same-exchange peers via EquityQuery screener (0.15s)
    3. Discover global comparables via screener (no exchange filter)
    4. Enrich all peers with deep metrics via concurrent .info calls (0.5s)
    5. Cache results in memory (1-hour TTL)

Total latency: ~1.5s first call, instant on repeat.

The ``.BO`` classification fallback uses ``.NS`` ONLY to infer sector
and industry metadata — never as a ticker substitution.  A ``.BO`` query
always returns ``.BO`` peers.
"""

from __future__ import annotations

import logging
import time as _time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import yfinance as yf
from yfinance.screener import EquityQuery, screen

from app.services.exchange_info import _extract_suffix

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# IN-MEMORY CACHE
# ──────────────────────────────────────────────

_PEER_CACHE: dict[str, tuple[float, dict]] = {}
CACHE_TTL = 3600  # 1 hour


def _cache_get(ticker: str) -> dict | None:
    """Return cached result if within TTL, else None."""
    entry = _PEER_CACHE.get(ticker)
    if entry is None:
        return None
    ts, result = entry
    if _time.time() - ts > CACHE_TTL:
        del _PEER_CACHE[ticker]
        return None
    return result


def _cache_set(ticker: str, result: dict) -> None:
    _PEER_CACHE[ticker] = (_time.time(), result)


# ──────────────────────────────────────────────
# EXCHANGE CODE MAPPING
# ──────────────────────────────────────────────
# Maps ticker suffix → list of Yahoo Screener exchange codes.
# Verified by live testing against the screener API.

SUFFIX_TO_SCREENER_CODES: dict[str, list[str]] = {
    # US — all 6 sub-exchanges for full coverage
    "": ["NMS", "NYQ", "NGM", "NCM", "ASE", "PCX"],
    # India
    ".NS": ["NSI"],
    ".BO": ["BSE"],
    # Europe
    ".L":  ["LSE", "IOB"],
    ".DE": ["GER"],
    ".PA": ["PAR"],
    ".AS": ["AMS"],
    ".MI": ["MIL"],
    ".MC": ["MCE"],
    ".BR": ["BRU"],
    ".ST": ["STO"],
    ".OL": ["OSL"],
    ".HE": ["HEL"],
    ".CO": ["CPH"],
    ".VN": ["VSE"],
    # Asia-Pacific
    ".T":  ["JPX"],
    ".HK": ["HKG"],
    ".KS": ["KSC"],
    ".KQ": ["KOE"],
    ".SI": ["SES"],
    ".AX": ["ASX"],
    ".TW": ["TAI"],
    # Americas
    ".TO": ["TOR"],
    ".SA": ["SAO"],
    # Africa
    ".JO": ["JNB"],
}

# Suffix → short exchange code for display (aligned with exchange_info.py)
SUFFIX_TO_DISPLAY_CODE: dict[str, str] = {
    "": "US", ".NS": "NS", ".BO": "BO", ".L": "L", ".DE": "DE",
    ".PA": "PA", ".AS": "AS", ".MI": "MI", ".MC": "MC", ".BR": "BR",
    ".ST": "ST", ".OL": "OL", ".HE": "HE", ".CO": "CO", ".VN": "VN",
    ".T": "T", ".HK": "HK", ".KS": "KS", ".KQ": "KQ", ".SI": "SI",
    ".AX": "AX", ".TW": "TW", ".TO": "TO", ".SA": "SA", ".JO": "JO",
}

# Indian sectoral index benchmarks
INDIAN_SECTOR_INDICES: dict[str, str] = {
    "Information Technology": "^CNXIT",
    "Financial Services": "^NSEBANK",
    "Pharmaceuticals": "^CNXPHARMA",
    "Automobile": "^CNXAUTO",
    "Automobile and Auto Components": "^CNXAUTO",
    "Metals & Mining": "^CNXMETAL",
    "FMCG": "^CNXFMCG",
    "Fast Moving Consumer Goods": "^CNXFMCG",
    "Infrastructure": "^CNXINFRA",
    "Construction": "^CNXINFRA",
    "Oil Gas & Consumable Fuels": "^CNXENERGY",
    "Consumer Services": "^CNXSERVICE",
}

# Enrichment thread pool — shared across requests
_ENRICHMENT_POOL = ThreadPoolExecutor(max_workers=12)
# Rate-limit concurrent yfinance API calls to avoid 429s
_YF_SEMAPHORE = threading.Semaphore(6)


# ──────────────────────────────────────────────
# TICKER CLASSIFICATION
# ──────────────────────────────────────────────

def _classify_ticker(ticker: str) -> dict | None:
    """
    Fetch sector, industry, marketCap, and exchange for a ticker.

    For .BO tickers where metadata is missing, falls back to .NS
    for classification inference only — the .BO ticker is never substituted.
    """
    try:
        info = yf.Ticker(ticker).info
        sector = info.get("sector")
        industry = info.get("industry")
        market_cap = info.get("marketCap")
    except Exception as e:
        logger.warning("Failed to classify %s: %s", ticker, e)
        return None

    # .BO fallback: use .NS for metadata inference only
    if _extract_suffix(ticker) == ".BO" and (not sector or not industry):
        base = ticker.replace(".BO", "")
        ns_ticker = f"{base}.NS"
        try:
            ns_info = yf.Ticker(ns_ticker).info
            if not sector:
                sector = ns_info.get("sector")
            if not industry:
                industry = ns_info.get("industry")
            logger.info(
                "Inferred classification for %s from %s: %s / %s",
                ticker, ns_ticker, sector, industry,
            )
        except Exception:
            pass

    if not sector or not industry:
        return None

    return {
        "sector": sector,
        "industry": industry,
        "market_cap": market_cap,
        "info": info,  # Pass full info for metric extraction
    }


# ──────────────────────────────────────────────
# SCREENER-BASED PEER DISCOVERY
# ──────────────────────────────────────────────

def _build_exchange_query(screener_codes: list[str]) -> EquityQuery:
    """Build an OR query across multiple exchange codes."""
    if len(screener_codes) == 1:
        return EquityQuery("eq", ["exchange", screener_codes[0]])
    return EquityQuery("or", [
        EquityQuery("eq", ["exchange", code])
        for code in screener_codes
    ])


def _discover_peers(
    sector: str,
    industry: str | None,
    screener_codes: list[str],
    reference_mcap: int | None,
    size: int = 25,
    mcap_band: tuple[float, float] = (0.1, 10.0),
) -> list[dict]:
    """
    Discover peers via yfinance Screener.

    Queries sector + exchange, optionally filters by market cap proximity
    using the provided ``mcap_band`` multipliers, and sorts by market cap
    descending.  When *industry* is provided it is added to the query.
    """
    try:
        filters = [
            EquityQuery("eq", ["sector", sector]),
            _build_exchange_query(screener_codes),
        ]

        # Industry filter — narrows results to the same business line
        if industry:
            filters.append(EquityQuery("eq", ["industry", industry]))

        # Market cap proximity filter — only if reference mcap is known
        if reference_mcap and reference_mcap > 0:
            mcap_lower = int(reference_mcap * mcap_band[0])
            mcap_upper = int(reference_mcap * mcap_band[1])
            filters.append(
                EquityQuery("btwn", ["intradaymarketcap", mcap_lower, mcap_upper])
            )

        query = EquityQuery("and", filters)
        result = screen(query, size=size, sortField="intradaymarketcap", sortAsc=False)
        return result.get("quotes", [])

    except Exception as e:
        logger.warning("Screener discovery failed (sector=%s): %s", sector, e)

        # Retry without mcap + industry filters in case the combo causes a 400
        try:
            filters_no_mcap = [
                EquityQuery("eq", ["sector", sector]),
                _build_exchange_query(screener_codes),
            ]
            query = EquityQuery("and", filters_no_mcap)
            result = screen(query, size=size, sortField="intradaymarketcap", sortAsc=False)
            return result.get("quotes", [])
        except Exception as retry_err:
            logger.error("Screener retry also failed: %s", retry_err)
            return []


# ──────────────────────────────────────────────
# METRIC ENRICHMENT
# ──────────────────────────────────────────────

def _extract_metrics_from_info(info: dict, ticker: str) -> dict:
    """Extract the standardised metrics dict from a yf.Ticker().info response."""
    # Compute YTD return
    ytd_return = None
    current_price = info.get("currentPrice") or info.get("regularMarketPrice")
    if current_price:
        try:
            start = datetime(datetime.now().year, 1, 1).strftime("%Y-%m-%d")
            hist = yf.Ticker(ticker).history(start=start)
            if not hist.empty:
                first_close = hist["Close"].iloc[0]
                ytd_return = round(((current_price - first_close) / first_close) * 100, 2)
        except Exception:
            pass

    raw_rating = info.get("recommendationKey")
    # Treat "none" as missing — don't let the UI display the literal word
    analyst_rating = raw_rating if raw_rating and raw_rating.lower() != "none" else None

    metrics = {
        "ticker": ticker,
        "name": info.get("shortName") or info.get("longName") or ticker,
        "ytd_return_pct": ytd_return,
        "pe_ratio": _safe_round(info.get("trailingPE")),
        "pb_ratio": _safe_round(info.get("priceToBook")),
        "roe_pct": _safe_round(
            info.get("returnOnEquity") * 100 if info.get("returnOnEquity") else None
        ),
        "debt_to_equity": _safe_round(info.get("debtToEquity")),
        "market_cap": info.get("marketCap"),
        "analyst_rating": analyst_rating,
    }
    return _sanitize_metrics(metrics)


def _enrich_ticker(ticker: str) -> dict:
    """Fetch full metrics for a single ticker via yf.Ticker().info."""
    try:
        with _YF_SEMAPHORE:
            info = yf.Ticker(ticker).info
        return _extract_metrics_from_info(info, ticker)
    except Exception as e:
        logger.warning("Enrichment failed for %s: %s", ticker, e)
        return _empty_metrics(ticker)


def _enrich_batch(tickers: list[str]) -> dict[str, dict]:
    """Enrich multiple tickers concurrently via ThreadPoolExecutor."""
    results: dict[str, dict] = {}
    futures = {
        _ENRICHMENT_POOL.submit(_enrich_ticker, t): t
        for t in tickers
    }
    for future in as_completed(futures, timeout=10):
        t = futures[future]
        try:
            results[t] = future.result()
        except Exception as e:
            logger.warning("Enrichment future failed for %s: %s", t, e)
            results[t] = _empty_metrics(t)
    return results


def _empty_metrics(ticker: str) -> dict:
    return {
        "ticker": ticker,
        "name": ticker,
        "ytd_return_pct": None,
        "pe_ratio": None,
        "pb_ratio": None,
        "roe_pct": None,
        "debt_to_equity": None,
        "market_cap": None,
        "analyst_rating": None,
    }


def _safe_round(val, digits=2):
    if val is None:
        return None
    try:
        return round(float(val), digits)
    except (TypeError, ValueError):
        return None



# Substrings that signal a non-primary (wrapper) listing.
# We want the *actual company*, not an ADR, CDR, CEDEAR, or DRN of it.
_DERIVATIVE_KEYWORDS = (
    " CDR ", " ADR", " DRN", "CEDEAR", " REPR ",
    " DR ", "_DR ", " C/WTS",
)


def _is_derivative_listing(quote: dict) -> bool:
    """Return True if the screener quote looks like a derivative wrapper."""
    name = (quote.get("shortName") or quote.get("longName") or "").upper()
    return any(kw in name for kw in _DERIVATIVE_KEYWORDS)


# Sensible upper bounds — anything beyond these is data-quality noise.
_METRIC_BOUNDS: dict[str, tuple[float | None, float | None]] = {
    "pe_ratio":       (-5.0, 2000.0),    # negative P/E can occur but < -5 is junk
    "pb_ratio":       (0.0, 500.0),
    "roe_pct":        (-500.0, 500.0),
    "debt_to_equity": (0.0, 2000.0),
}


def _sanitize_metrics(m: dict) -> dict:
    """Null-out obviously broken metric values instead of showing garbage."""
    for key, (lo, hi) in _METRIC_BOUNDS.items():
        val = m.get(key)
        if val is None:
            continue
        if (lo is not None and val < lo) or (hi is not None and val > hi):
            m[key] = None
    return m


# ──────────────────────────────────────────────
# MAIN RESOLVER
# ──────────────────────────────────────────────

def _is_indian(ticker: str) -> bool:
    return _extract_suffix(ticker) in (".NS", ".BO")


async def resolve_peers(ticker: str) -> dict:
    """
    Resolve sector peers for a ticker dynamically.

    Uses yfinance Screener for real-time peer discovery — works for ANY
    listed ticker, not limited to pre-seeded universes.

    Returns:
        - queried_ticker_metrics: full metrics for the queried ticker
        - sector_peers: same-exchange, same-sector peers (5–8), filtered
          by market cap proximity (0.1x–10x)
        - global_comparables: cross-exchange, same-sector peers (3–5)
        - sector_benchmark: Indian sectoral index (if applicable)
    """
    # Check cache first
    cached = _cache_get(ticker)
    if cached is not None:
        logger.info("Peer cache hit for %s", ticker)
        return cached

    # 1. Classify the ticker
    classification = _classify_ticker(ticker)
    if classification is None:
        result = _empty_result(ticker, "Could not determine sector/industry for this ticker.")
        return result

    sector = classification["sector"]
    industry = classification["industry"]
    reference_mcap = classification["market_cap"]
    ticker_info = classification["info"]

    # Extract suffix and screener codes
    suffix = _extract_suffix(ticker)
    screener_codes = SUFFIX_TO_SCREENER_CODES.get(suffix)
    display_code = SUFFIX_TO_DISPLAY_CODE.get(suffix, suffix.lstrip(".") or "US")

    if screener_codes is None:
        result = _empty_result(
            ticker,
            f"Exchange '{suffix}' is not yet supported for peer discovery.",
        )
        # Still return the queried ticker's own metrics
        result["queried_ticker_metrics"] = _extract_metrics_from_info(ticker_info, ticker)
        result["sector"] = sector
        result["industry"] = industry
        return result

    is_indian = _is_indian(ticker)

    # 2. Discover same-exchange sector peers (sector-level for breadth)
    local_quotes = _discover_peers(
        sector=sector,
        industry=None,  # Sector-level for broader coverage
        screener_codes=screener_codes,
        reference_mcap=reference_mcap,
        size=25,
    )

    # Filter out the queried ticker and extract peer symbols
    local_symbols = [
        q["symbol"] for q in local_quotes
        if q.get("symbol") != ticker
    ][:8]

    # 3. Discover global comparables
    #    Tighter than local: same sector AND industry, narrower mcap band,
    #    and filter out non-primary listings (DRN, CDR, ADR wrappers).
    try:
        global_filters = [EquityQuery("eq", ["sector", sector])]
        if industry:
            global_filters.append(EquityQuery("eq", ["industry", industry]))
        if reference_mcap and reference_mcap > 0:
            mcap_lower = int(reference_mcap * 0.25)
            mcap_upper = int(reference_mcap * 4)
            global_filters.append(
                EquityQuery("btwn", ["intradaymarketcap", mcap_lower, mcap_upper]),
            )
        global_query = EquityQuery("and", global_filters)
        global_result = screen(global_query, size=30, sortField="intradaymarketcap", sortAsc=False)
        global_quotes = global_result.get("quotes", [])
    except Exception as e:
        logger.warning("Global screener failed: %s", e)
        global_quotes = []

    # Exclude: queried ticker, local peers, and NS/BO mirrors of the queried ticker
    local_set = {ticker} | set(local_symbols)
    ticker_base = ticker.split(".")[0] if "." in ticker else ticker
    mirror_suffixes = [".NS", ".BO"]
    if _extract_suffix(ticker) in mirror_suffixes:
        for ms in mirror_suffixes:
            local_set.add(f"{ticker_base}{ms}")

    global_symbols = [
        q["symbol"] for q in global_quotes
        if q.get("symbol") not in local_set
           and q.get("exchange") not in set(screener_codes)  # different exchange
           and not _is_derivative_listing(q)  # skip ADR/CDR/DRN wrappers
    ][:5]

    # 4. Indian sectoral benchmark
    sector_benchmark = None
    if is_indian:
        index_ticker = INDIAN_SECTOR_INDICES.get(sector)
        if index_ticker:
            try:
                sector_benchmark = _enrich_ticker(index_ticker)
            except Exception:
                pass

    # 5. Enrich all tickers concurrently (queried + local + global)
    all_tickers_to_enrich = [ticker] + local_symbols + global_symbols
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique_tickers: list[str] = []
    for t in all_tickers_to_enrich:
        if t not in seen:
            seen.add(t)
            unique_tickers.append(t)

    # Use the already-fetched info for the queried ticker
    enriched: dict[str, dict] = {}
    enriched[ticker] = _extract_metrics_from_info(ticker_info, ticker)

    # Enrich the rest concurrently
    peers_to_enrich = [t for t in unique_tickers if t != ticker]
    if peers_to_enrich:
        peer_metrics = _enrich_batch(peers_to_enrich)
        enriched.update(peer_metrics)

    # 6. Build response
    result = {
        "ticker": ticker,
        "sector": sector,
        "industry": industry,
        "exchange_code": display_code,
        "queried_ticker_metrics": enriched.get(ticker, _empty_metrics(ticker)),
        "sector_peers": [
            enriched.get(sym, _empty_metrics(sym))
            for sym in local_symbols
        ],
        "global_comparables": [
            enriched.get(sym, _empty_metrics(sym))
            for sym in global_symbols
        ],
        "sector_benchmark": sector_benchmark,
    }

    # Cache the result
    _cache_set(ticker, result)

    return result


def _empty_result(ticker: str, reason: str) -> dict:
    suffix = _extract_suffix(ticker)
    display_code = SUFFIX_TO_DISPLAY_CODE.get(suffix, suffix.lstrip(".") or "US")
    return {
        "ticker": ticker,
        "sector": None,
        "industry": None,
        "exchange_code": display_code,
        "queried_ticker_metrics": _empty_metrics(ticker),
        "sector_peers": [],
        "global_comparables": [],
        "sector_benchmark": None,
        "note": reason,
    }
