"""
Exchange information and market status service.
Maps ticker suffixes to exchange metadata and determines open/closed status.
"""

from datetime import datetime, time
from zoneinfo import ZoneInfo


# ─── Exchange Database ───
EXCHANGES = {
    ".NS": {
        "code": "NSE",
        "name": "National Stock Exchange",
        "region": "India",
        "flag": "🇮🇳",
        "timezone": "Asia/Kolkata",
        "open": time(9, 15),
        "close": time(15, 30),
        "weekend": [5, 6],  # Saturday, Sunday
    },
    ".BO": {
        "code": "BSE",
        "name": "Bombay Stock Exchange",
        "region": "India",
        "flag": "🇮🇳",
        "timezone": "Asia/Kolkata",
        "open": time(9, 15),
        "close": time(15, 30),
        "weekend": [5, 6],
    },
    ".T": {
        "code": "TSE",
        "name": "Tokyo Stock Exchange",
        "region": "Japan",
        "flag": "🇯🇵",
        "timezone": "Asia/Tokyo",
        "open": time(9, 0),
        "close": time(15, 0),
        "weekend": [5, 6],
    },
    ".HK": {
        "code": "HKEX",
        "name": "Hong Kong Stock Exchange",
        "region": "Hong Kong",
        "flag": "🇭🇰",
        "timezone": "Asia/Hong_Kong",
        "open": time(9, 30),
        "close": time(16, 0),
        "weekend": [5, 6],
    },
    ".L": {
        "code": "LSE",
        "name": "London Stock Exchange",
        "region": "United Kingdom",
        "flag": "🇬🇧",
        "timezone": "Europe/London",
        "open": time(8, 0),
        "close": time(16, 30),
        "weekend": [5, 6],
    },
    ".DE": {
        "code": "XETRA",
        "name": "Deutsche Börse",
        "region": "Germany",
        "flag": "🇩🇪",
        "timezone": "Europe/Berlin",
        "open": time(9, 0),
        "close": time(17, 30),
        "weekend": [5, 6],
    },
    ".PA": {
        "code": "ENX",
        "name": "Euronext Paris",
        "region": "France",
        "flag": "🇫🇷",
        "timezone": "Europe/Paris",
        "open": time(9, 0),
        "close": time(17, 30),
        "weekend": [5, 6],
    },
    ".TO": {
        "code": "TSX",
        "name": "Toronto Stock Exchange",
        "region": "Canada",
        "flag": "🇨🇦",
        "timezone": "America/Toronto",
        "open": time(9, 30),
        "close": time(16, 0),
        "weekend": [5, 6],
    },
    ".AX": {
        "code": "ASX",
        "name": "Australian Securities Exchange",
        "region": "Australia",
        "flag": "🇦🇺",
        "timezone": "Australia/Sydney",
        "open": time(10, 0),
        "close": time(16, 0),
        "weekend": [5, 6],
    },
    ".SS": {
        "code": "SSE",
        "name": "Shanghai Stock Exchange",
        "region": "China",
        "flag": "🇨🇳",
        "timezone": "Asia/Shanghai",
        "open": time(9, 30),
        "close": time(15, 0),
        "weekend": [5, 6],
    },
    ".SZ": {
        "code": "SZSE",
        "name": "Shenzhen Stock Exchange",
        "region": "China",
        "flag": "🇨🇳",
        "timezone": "Asia/Shanghai",
        "open": time(9, 30),
        "close": time(15, 0),
        "weekend": [5, 6],
    },
    ".KS": {
        "code": "KRX",
        "name": "Korea Exchange",
        "region": "South Korea",
        "flag": "🇰🇷",
        "timezone": "Asia/Seoul",
        "open": time(9, 0),
        "close": time(15, 30),
        "weekend": [5, 6],
    },
}

# Default for US tickers (no suffix or common US suffixes)
US_DEFAULT = {
    "code": "NYSE",
    "name": "New York Stock Exchange",
    "region": "United States",
    "flag": "🇺🇸",
    "timezone": "America/New_York",
    "open": time(9, 30),
    "close": time(16, 0),
    "weekend": [5, 6],
    "is_crypto": False,
}

# Crypto market (24/7)
CRYPTO_DEFAULT = {
    "code": "CRYPTO",
    "name": "Cryptocurrency Market",
    "region": "Global",
    "flag": "₿",
    "timezone": "UTC",
    "open": time(0, 0),
    "close": time(23, 59),
    "weekend": [],  # No weekends — 24/7
    "is_crypto": True,
}

# Currency pair suffixes that indicate crypto
CRYPTO_QUOTE_CURRENCIES = ('-USD', '-EUR', '-GBP', '-JPY', '-KRW', '-INR', '-USDT', '-USDC', '-BTC', '-ETH')


def _is_crypto_ticker(ticker: str) -> bool:
    """Detect if ticker is a cryptocurrency pair (e.g. BTC-USD, ETH-EUR)."""
    return any(ticker.upper().endswith(suffix) for suffix in CRYPTO_QUOTE_CURRENCIES)


def _extract_suffix(ticker: str) -> str:
    """Extract exchange suffix from ticker (e.g. '.NS' from 'RELIANCE.NS')."""
    parts = ticker.split(".")
    if len(parts) >= 2:
        return "." + parts[-1]
    return ""


def get_exchange_info(ticker: str) -> dict:
    """Get exchange metadata for a ticker."""
    if _is_crypto_ticker(ticker):
        exchange = CRYPTO_DEFAULT
    else:
        suffix = _extract_suffix(ticker)
        exchange = EXCHANGES.get(suffix, US_DEFAULT)
    return {
        "code": exchange["code"],
        "name": exchange["name"],
        "region": exchange["region"],
        "flag": exchange["flag"],
        "timezone": exchange["timezone"],
        "open_time": exchange["open"].strftime("%H:%M"),
        "close_time": exchange["close"].strftime("%H:%M"),
        "is_crypto": exchange.get("is_crypto", False),
    }


def get_market_status(ticker: str) -> dict:
    """
    Get current market status for a ticker.
    Returns exchange info + open/closed status + local time.
    """
    if _is_crypto_ticker(ticker):
        exchange = CRYPTO_DEFAULT
    else:
        suffix = _extract_suffix(ticker)
        exchange = EXCHANGES.get(suffix, US_DEFAULT)

    is_crypto = exchange.get("is_crypto", False)
    tz = ZoneInfo(exchange["timezone"])
    now = datetime.now(tz)
    tz_abbr = now.strftime("%Z")

    if is_crypto:
        return {
            "exchange": exchange["code"],
            "exchange_name": exchange["name"],
            "region": exchange["region"],
            "flag": exchange["flag"],
            "timezone": exchange["timezone"],
            "tz_abbr": tz_abbr,
            "local_time": now.isoformat(),
            "local_time_formatted": now.strftime("%H:%M:%S"),
            "trading_hours": "24/7",
            "status": "open",
            "status_detail": "Crypto markets trade 24/7",
            "is_open": True,
            "is_crypto": True,
        }

    market_open = exchange["open"]
    market_close = exchange["close"]
    weekend_days = exchange["weekend"]

    is_weekend = now.weekday() in weekend_days
    current_time = now.time()

    if is_weekend:
        status = "closed"
        status_detail = f"Weekend — reopens Monday at {market_open.strftime('%H:%M')}"
    elif current_time < market_open:
        status = "pre-market"
        status_detail = f"Opens at {market_open.strftime('%H:%M')}"
    elif current_time > market_close:
        status = "closed"
        status_detail = f"Closed at {market_close.strftime('%H:%M')}"
    else:
        status = "open"
        status_detail = f"Closes at {market_close.strftime('%H:%M')}"

    return {
        "exchange": exchange["code"],
        "exchange_name": exchange["name"],
        "region": exchange["region"],
        "flag": exchange["flag"],
        "timezone": exchange["timezone"],
        "tz_abbr": tz_abbr,
        "local_time": now.isoformat(),
        "local_time_formatted": now.strftime("%H:%M:%S"),
        "trading_hours": f"{market_open.strftime('%H:%M')} – {market_close.strftime('%H:%M')} {tz_abbr}",
        "status": status,
        "status_detail": status_detail,
        "is_open": status == "open",
        "is_crypto": False,
    }


def is_market_open(ticker: str) -> bool:
    """Quick check if market is currently open for trading."""
    return get_market_status(ticker)["is_open"]


def is_crypto(ticker: str) -> bool:
    """Check if ticker is a cryptocurrency."""
    return _is_crypto_ticker(ticker)
