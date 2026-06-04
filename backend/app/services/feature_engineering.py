"""
QuantScope — Feature Engineering Service
Generates technical indicators via TA-Lib, computes correlation matrix,
feature importance (RF + XGBoost), and PCA dimensionality reduction.
"""

import numpy as np
import pandas as pd
try:
    import talib  # noqa: F401 — optional, not used in Phase 1 strategy templates
except ImportError:
    talib = None  # type: ignore[assignment]
from sklearn.ensemble import RandomForestClassifier
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from app.services.data_pipeline import fetch_ohlcv, handle_missing_data, compute_returns
from app.config import settings


# ─────────────────────────────────────────────
# TA-LIB INDICATOR GENERATION
# ─────────────────────────────────────────────

def generate_all_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate ~25 ML-ready technical features from OHLCV data using TA-Lib.

    All features are:
    - Normalized (dimensionless) — no raw price or volume values
    - Stationary — work across different price levels and time periods
    - ML-ready — no extreme outliers from raw price scales

    Returns a new DataFrame with the original OHLCV + all features.
    """
    features = df.copy()
    o, h, l, c, v = (
        df["open"].values,
        df["high"].values,
        df["low"].values,
        df["close"].values,
        df["volume"].values.astype(float),
    )

    # ── Momentum (already bounded or dimensionless) ──
    features["rsi_14"] = talib.RSI(c, timeperiod=14)          # 0–100

    slowk, slowd = talib.STOCH(h, l, c, fastk_period=14, slowk_period=3, slowd_period=3)
    features["stoch_k"] = slowk                                # 0–100
    features["stoch_d"] = slowd                                # 0–100
    features["stoch_kd_diff"] = slowk - slowd                 # crossover signal (-100 to +100)

    features["williams_r"] = talib.WILLR(h, l, c, timeperiod=14)  # -100–0
    features["roc_10"] = talib.ROC(c, timeperiod=10)          # % change, already normalized
    features["cci_14"] = talib.CCI(h, l, c, timeperiod=14)    # typically -200 to +200

    # ── Trend: normalized vs price level (key fix) ──
    macd_raw, macd_signal_raw, macd_hist_raw = talib.MACD(
        c, fastperiod=12, slowperiod=26, signalperiod=9
    )
    # Normalize by price so RELIANCE (Rs.1280) and NOK ($4) are comparable
    safe_c = np.where(c != 0, c, 1.0)
    features["macd_pct"] = macd_raw / safe_c * 100           # MACD as % of price
    features["macd_signal_pct"] = macd_signal_raw / safe_c * 100
    features["macd_hist_pct"] = macd_hist_raw / safe_c * 100 # histogram as % of price

    # Price vs moving averages — captures trend direction without price scale
    ema_20 = talib.EMA(c, timeperiod=20)
    sma_50 = talib.SMA(c, timeperiod=50)
    features["price_vs_ema20"] = np.where(ema_20 != 0, (c - ema_20) / ema_20 * 100, 0)   # % above/below EMA
    features["price_vs_sma50"] = np.where(sma_50 != 0, (c - sma_50) / sma_50 * 100, 0)   # % above/below SMA
    features["ema20_vs_sma50"] = np.where(sma_50 != 0, (ema_20 - sma_50) / sma_50 * 100, 0)  # MA crossover

    features["adx_14"] = talib.ADX(h, l, c, timeperiod=14)   # 0–100, trend strength

    # ── Volatility: already normalized or normalized here ──
    upper, middle, lower = talib.BBANDS(c, timeperiod=20, nbdevup=2, nbdevdn=2)
    # %B: where is price within the bands (0 = at lower, 1 = at upper, 0.5 = middle)
    features["bb_pct_b"] = np.where(
        (upper - lower) != 0, (c - lower) / (upper - lower), 0.5
    )
    # Bandwidth: how wide are the bands relative to middle (low = squeeze, high = expansion)
    features["bb_bandwidth"] = np.where(middle != 0, (upper - lower) / middle * 100, 0)

    # ATR as % of price — measures volatility relative to price level
    atr_14 = talib.ATR(h, l, c, timeperiod=14)
    features["atr_pct"] = np.where(safe_c != 0, atr_14 / safe_c * 100, 0)

    # ── Volume: normalized to be cross-comparable ──
    features["mfi_14"] = talib.MFI(h, l, c, v, timeperiod=14)  # 0–100, already normalized

    # OBV rate-of-change (20-day % change) — direction matters, not magnitude
    obv = talib.OBV(c, v)
    obv_series = pd.Series(obv)
    obv_shifted = obv_series.shift(20)
    features["obv_roc_20"] = np.where(
        obv_shifted != 0, (obv_series - obv_shifted) / np.abs(obv_shifted) * 100, 0
    )

    # Volume ratio: today's volume vs 20-day average (>1 = above avg, <1 = below)
    v_series = pd.Series(v)
    vol_ma = v_series.rolling(20).mean()
    features["volume_ratio"] = np.where(vol_ma != 0, v_series / vol_ma, 1.0)

    # Chaikin Money Flow (-1 to +1, measures buying/selling pressure)
    money_flow_mult = np.where(
        (h - l) != 0, ((c - l) - (h - c)) / (h - l), 0.0
    )
    money_flow_vol = money_flow_mult * v
    mf_series = pd.Series(money_flow_vol)
    v_rolling = pd.Series(v).rolling(20).sum()
    features["cmf_20"] = np.where(
        v_rolling != 0, mf_series.rolling(20).sum() / v_rolling, 0.0
    )

    # ── 🔑 LAGGED RETURNS — most predictive features in short-term forecasting ──
    # Use .values to avoid DatetimeIndex vs integer-index mismatch when assigning to features df.
    close_arr = pd.Series(c, index=features.index)
    features["return_1d"]  = close_arr.pct_change(1).values  * 100
    features["return_3d"]  = close_arr.pct_change(3).values  * 100
    features["return_5d"]  = close_arr.pct_change(5).values  * 100
    features["return_10d"] = close_arr.pct_change(10).values * 100
    features["return_20d"] = close_arr.pct_change(20).values * 100

    # ── 🔑 REALIZED VOLATILITY REGIME ──
    daily_ret = close_arr.pct_change()
    features["realized_vol_10d"] = daily_ret.rolling(10).std().values * 100
    features["realized_vol_20d"] = daily_ret.rolling(20).std().values * 100
    vol_20 = daily_ret.rolling(20).std()
    vol_50 = daily_ret.rolling(50).std()
    features["vol_regime"] = np.where(vol_50 != 0, vol_20 / vol_50, 1.0)

    # ── 🔑 BAR STRUCTURE (intraday information) ──
    bar_range = h - l
    features["close_position"] = np.where(
        bar_range != 0, (c - l) / bar_range, 0.5
    )
    features["bar_range_pct"] = np.where(safe_c != 0, bar_range / safe_c * 100, 0)
    # Overnight gap vs previous close
    prev_close = close_arr.shift(1)
    features["gap_pct"] = np.where(
        prev_close.notna() & (prev_close != 0),
        (pd.Series(o, index=features.index) - prev_close) / prev_close * 100,
        0.0
    )

    # ── 🔑 RSI MOMENTUM (rate of change of RSI, 5-day) ──
    rsi_arr = pd.Series(talib.RSI(c, timeperiod=14), index=features.index)
    features["rsi_change_5d"] = rsi_arr.diff(5).values

    # Candlestick patterns: clean binary
    features["cdl_doji"] = np.sign(talib.CDLDOJI(o, h, l, c).astype(float))
    features["cdl_hammer"] = np.sign(talib.CDLHAMMER(o, h, l, c).astype(float))
    features["cdl_engulfing"] = np.sign(talib.CDLENGULFING(o, h, l, c).astype(float))

    # ══════════════════════════════════════════════════════════════════════
    # ── COMPOSITE SIGNALS — pre-computed trading patterns for ML ──
    # These encode domain expertise directly, so the model starts with
    # meaningful combinations rather than raw numbers to figure out.
    # ══════════════════════════════════════════════════════════════════════

    cs = pd.Series(c)
    hs = pd.Series(h)
    ls = pd.Series(l)
    vs = pd.Series(v)

    # ─── GOLDEN CROSS / DEATH CROSS (SMA 50 vs SMA 200) ───
    # The most-followed trend-following signal in global markets.
    # +1 = golden cross (bullish), -1 = death cross (bearish), 0 = neutral
    sma50  = cs.rolling(50).mean()
    sma200 = cs.rolling(200).mean()
    golden_zone = np.sign((sma50 - sma200).fillna(0))  # ongoing: +1 or -1
    # Fresh crossover: detect the exact bar where cross happened
    prev_sma50  = sma50.shift(1)
    prev_sma200 = sma200.shift(1)
    golden_cross_fresh = (
        ((sma50 > sma200) & (prev_sma50 <= prev_sma200)).astype(int)
        - ((sma50 < sma200) & (prev_sma50 >= prev_sma200)).astype(int)
    )
    features["golden_cross_zone"]  = golden_zone.values           # ongoing trend (+1/-1)
    features["golden_cross_fresh"] = golden_cross_fresh.values    # fresh signal (1/-1/0)

    # ─── EMA RIBBON ALIGNMENT (8 / 21 / 55) ───
    # When all 3 EMAs are stacked in order (8>21>55 for bull, 8<21<55 for bear),
    # it signals a strong sustained trend. Inspired by Darvas box methodology.
    ema8  = cs.ewm(span=8, adjust=False).mean()
    ema21 = cs.ewm(span=21, adjust=False).mean()
    ema55 = cs.ewm(span=55, adjust=False).mean()
    bull_ribbon = ((ema8 > ema21) & (ema21 > ema55)).astype(int)
    bear_ribbon = ((ema8 < ema21) & (ema21 < ema55)).astype(int)
    features["ema_ribbon"] = (bull_ribbon - bear_ribbon).values   # +1 bull, -1 bear, 0 mixed

    # ─── MACD FRESH CROSSOVER ───
    # The moment MACD crosses its signal line — more actionable than raw MACD value.
    # +1 = bullish cross (MACD crosses above signal), -1 = bearish cross
    macd_s   = pd.Series(macd_raw)
    signal_s = pd.Series(macd_signal_raw)
    prev_macd   = macd_s.shift(1)
    prev_signal = signal_s.shift(1)
    macd_bull_cross = ((macd_s > signal_s) & (prev_macd <= prev_signal)).astype(int)
    macd_bear_cross = ((macd_s < signal_s) & (prev_macd >= prev_signal)).astype(int)
    features["macd_crossover"] = (macd_bull_cross - macd_bear_cross).values  # +1/-1/0

    # MACD histogram sign change (leading indicator of crossover)
    hist_s = pd.Series(macd_hist_raw)
    features["macd_hist_flip"] = np.sign(hist_s.diff(1).fillna(0)).values

    # ─── RSI REGIME ZONES ───
    # Instead of raw RSI (0–100), encode the trading zone.
    # Oversold (<30) = likely bounce zone, Overbought (>70) = likely pullback zone
    rsi_s = pd.Series(talib.RSI(c, timeperiod=14))
    rsi_regime = pd.Series(0, index=rsi_s.index)  # Neutral
    rsi_regime[rsi_s < 30] = -1   # Oversold (counterintuitively often precedes bounce)
    rsi_regime[rsi_s > 70] =  1   # Overbought (often precedes pullback)
    features["rsi_regime"] = rsi_regime.values

    # RSI divergence proxy: price makes new high but RSI does not
    price_new_high = (cs > cs.rolling(14).max().shift(1)).astype(int)
    rsi_new_high   = (rsi_s > rsi_s.rolling(14).max().shift(1)).astype(int)
    features["rsi_divergence"] = (price_new_high - rsi_new_high).values  # -1 = bearish divergence

    # ─── STOCHASTIC CROSSOVER IN EXTREME ZONES ───
    # Stochastic crossover only carries signal power when in extreme zones (oversold/overbought).
    stoch_k_s = pd.Series(slowk)
    stoch_d_s = pd.Series(slowd)
    prev_k = stoch_k_s.shift(1)
    prev_d = stoch_d_s.shift(1)
    stoch_bull = ((stoch_k_s > stoch_d_s) & (prev_k <= prev_d) & (stoch_k_s < 30)).astype(int)  # cross in oversold
    stoch_bear = ((stoch_k_s < stoch_d_s) & (prev_k >= prev_d) & (stoch_k_s > 70)).astype(int)  # cross in overbought
    features["stoch_signal"] = (stoch_bull - stoch_bear).values  # +1 buy / -1 sell / 0

    # ─── BOLLINGER BAND SQUEEZE (volatility compression → breakout setup) ───
    # When bandwidth is at a 120-day low, a big move is often coming (but direction unknown).
    bb_bw = pd.Series(features["bb_bandwidth"])
    bb_min_120 = bb_bw.rolling(120).min()
    features["bb_squeeze"] = (bb_bw <= bb_min_120 * 1.05).astype(int).values  # 1 = in squeeze

    # Bollinger breakout — price closing OUTSIDE the bands (momentum burst)
    bb_breakout_up   = (cs > pd.Series(upper)).astype(int)
    bb_breakout_down = (cs < pd.Series(lower)).astype(int)
    features["bb_breakout"] = (bb_breakout_up - bb_breakout_down).values  # +1 up / -1 down / 0

    # ─── VOLUME-CONFIRMED PRICE MOVES ───
    # A price move with above-average volume is more credible than one on thin volume.
    vol_avg_20 = vs.rolling(20).mean()
    high_vol    = (vs > vol_avg_20 * 1.5)           # volume > 1.5x average
    price_up    = cs.diff(1) > 0
    price_down  = cs.diff(1) < 0
    vol_confirm_up   = (high_vol & price_up).astype(int)
    vol_confirm_down = (high_vol & price_down).astype(int)
    features["vol_confirmed_move"] = (vol_confirm_up - vol_confirm_down).values  # +1/-1/0

    # ─── MULTI-INDICATOR TREND SCORE (-4 to +4) ───
    # Counts how many indicators agree on direction. The more that agree, the stronger the signal.
    # Each contributes +1 (bullish) or -1 (bearish) or 0 (neutral).
    trend_score = (
        golden_zone.values                              # SMA50 vs SMA200
        + features["ema_ribbon"]                        # EMA 8/21/55 stack
        + np.sign(pd.Series(macd_raw).fillna(0).values) # MACD above/below zero
        + np.sign(pd.Series(macd_hist_raw).fillna(0).values)  # MACD histogram direction
    )
    features["trend_score"] = trend_score  # -4 (all bearish) to +4 (all bullish)

    # ─── 52-WEEK HIGH/LOW PROXIMITY ───
    # Breaking above the 52-week high is one of the strongest known buy signals
    # (momentum continuation). Breaking below 52-week low = strong sell signal.
    high_52w = hs.rolling(252).max()
    low_52w  = ls.rolling(252).min()
    range_52w = (high_52w - low_52w).replace(0, np.nan)
    # Where is price in its 52-week range? 1.0 = at 52w high, 0.0 = at 52w low
    features["pct_52w_range"] = (
        (cs - low_52w) / range_52w
    ).fillna(0.5).values
    # Fresh 52-week high breakout (+1) or low breakdown (-1)
    features["52w_breakout"] = (
        (cs >= high_52w).astype(int) - (cs <= low_52w).astype(int)
    ).values

    return features


def get_feature_columns(df: pd.DataFrame) -> list[str]:
    """Get only the generated feature columns (exclude OHLCV)."""
    ohlcv = {"open", "high", "low", "close", "volume"}
    return [c for c in df.columns if c not in ohlcv]


def get_feature_metadata() -> list[dict]:
    """Return metadata about all generated features."""
    return [
        # Momentum (normalized)
        {"name": "rsi_14",          "category": "Momentum",   "description": "RSI (14-period, 0–100)"},
        {"name": "stoch_k",         "category": "Momentum",   "description": "Stochastic %K (14,3,3)"},
        {"name": "stoch_d",         "category": "Momentum",   "description": "Stochastic %D (14,3,3)"},
        {"name": "stoch_kd_diff",   "category": "Momentum",   "description": "Stochastic K–D crossover diff"},
        {"name": "williams_r",      "category": "Momentum",   "description": "Williams %R (14-period)"},
        {"name": "roc_10",          "category": "Momentum",   "description": "Rate of Change % (10-day)"},
        {"name": "cci_14",          "category": "Momentum",   "description": "Commodity Channel Index (14)"},
        {"name": "rsi_change_5d",   "category": "Momentum",   "description": "RSI 5-day momentum slope"},
        # Trend (normalized)
        {"name": "macd_pct",        "category": "Trend",      "description": "MACD as % of price"},
        {"name": "macd_signal_pct", "category": "Trend",      "description": "MACD Signal as % of price"},
        {"name": "macd_hist_pct",   "category": "Trend",      "description": "MACD Histogram as % of price"},
        {"name": "price_vs_ema20",  "category": "Trend",      "description": "Price vs EMA20 (% deviation)"},
        {"name": "price_vs_sma50",  "category": "Trend",      "description": "Price vs SMA50 (% deviation)"},
        {"name": "ema20_vs_sma50",  "category": "Trend",      "description": "EMA20 vs SMA50 (% crossover)"},
        {"name": "adx_14",          "category": "Trend",      "description": "ADX Trend Strength (14)"},
        # Volatility (normalized)
        {"name": "bb_pct_b",        "category": "Volatility", "description": "Bollinger %B (0=lower, 1=upper)"},
        {"name": "bb_bandwidth",    "category": "Volatility", "description": "Bollinger Bandwidth % of middle"},
        {"name": "atr_pct",         "category": "Volatility", "description": "ATR as % of price"},
        {"name": "realized_vol_10d","category": "Volatility", "description": "10-day realized volatility %"},
        {"name": "realized_vol_20d","category": "Volatility", "description": "20-day realized volatility %"},
        {"name": "vol_regime",      "category": "Volatility", "description": "Vol ratio: 20d vol / 50d vol"},
        # Volume (normalized)
        {"name": "mfi_14",          "category": "Volume",     "description": "Money Flow Index (14)"},
        {"name": "obv_roc_20",      "category": "Volume",     "description": "OBV 20-day rate of change %"},
        {"name": "volume_ratio",    "category": "Volume",     "description": "Volume vs 20-day average ratio"},
        {"name": "cmf_20",          "category": "Volume",     "description": "Chaikin Money Flow (20-day)"},
        # Bar Structure
        {"name": "close_position",  "category": "Bar",        "description": "Close in day's high-low range (0–1)"},
        {"name": "bar_range_pct",   "category": "Bar",        "description": "Day high-low range as % of close"},
        {"name": "gap_pct",         "category": "Bar",        "description": "Overnight gap % vs prev close"},
        # Returns (momentum)
        {"name": "return_1d",       "category": "Returns",    "description": "1-day lagged return %"},
        {"name": "return_3d",       "category": "Returns",    "description": "3-day lagged return %"},
        {"name": "return_5d",       "category": "Returns",    "description": "5-day lagged return %"},
        {"name": "return_10d",      "category": "Returns",    "description": "10-day lagged return %"},
        {"name": "return_20d",      "category": "Returns",    "description": "20-day lagged return %"},
        # Candlestick
        {"name": "cdl_doji",        "category": "Candlestick","description": "Doji (-1/0/1)"},
        {"name": "cdl_hammer",      "category": "Candlestick","description": "Hammer (-1/0/1)"},
        {"name": "cdl_engulfing",   "category": "Candlestick","description": "Engulfing (-1/0/1)"},
        # ── Composite Signals ──
        {"name": "golden_cross_zone",   "category": "Composite", "description": "SMA50 vs SMA200 zone (+1 bull / -1 bear)"},
        {"name": "golden_cross_fresh",  "category": "Composite", "description": "Fresh Golden/Death Cross event"},
        {"name": "ema_ribbon",          "category": "Composite", "description": "EMA 8/21/55 stack alignment"},
        {"name": "macd_crossover",      "category": "Composite", "description": "Fresh MACD line crossover"},
        {"name": "macd_hist_flip",      "category": "Composite", "description": "MACD histogram direction change"},
        {"name": "rsi_regime",          "category": "Composite", "description": "RSI zone: oversold(-1)/neutral/overbought(+1)"},
        {"name": "rsi_divergence",      "category": "Composite", "description": "Price/RSI bearish divergence proxy"},
        {"name": "stoch_signal",        "category": "Composite", "description": "Stochastic crossover in extreme zone"},
        {"name": "bb_squeeze",          "category": "Composite", "description": "Bollinger squeeze (low bandwidth = breakout setup)"},
        {"name": "bb_breakout",         "category": "Composite", "description": "Price outside Bollinger Bands"},
        {"name": "vol_confirmed_move",  "category": "Composite", "description": "Price move + high volume confirmation"},
        {"name": "trend_score",         "category": "Composite", "description": "Multi-indicator trend agreement (-4 to +4)"},
        {"name": "pct_52w_range",       "category": "Composite", "description": "Price position in 52-week high/low range"},
        {"name": "52w_breakout",        "category": "Composite", "description": "52-week high breakout (+1) or low breakdown (-1)"},
    ]


# ─────────────────────────────────────────────
# CORRELATION MATRIX
# ─────────────────────────────────────────────

def compute_correlation_matrix(
    df: pd.DataFrame,
    method: str = "pearson",
) -> dict:
    """
    Compute correlation matrix for feature columns.
    Returns matrix as nested lists + column names for charting.
    """
    feature_cols = get_feature_columns(df)
    feature_df = df[feature_cols].dropna()

    corr = feature_df.corr(method=method)

    return {
        "method": method,
        "columns": list(corr.columns),
        "matrix": [
            [round(float(v), 4) if pd.notna(v) else 0.0 for v in row]
            for row in corr.values
        ],
        "num_features": len(feature_cols),
    }


# ─────────────────────────────────────────────
# FEATURE IMPORTANCE
# ─────────────────────────────────────────────

def _create_signal_target(df: pd.DataFrame) -> pd.Series:
    """
    Create multi-class target for feature importance analysis.
    Buy=1, Hold=0, Sell=-1 based on forward returns.
    """
    forward_returns = df["close"].pct_change(settings.signal_forward_days).shift(-settings.signal_forward_days)

    target = pd.Series(0, index=df.index, name="signal")
    target[forward_returns > settings.signal_buy_threshold] = 1
    target[forward_returns < settings.signal_sell_threshold] = -1

    return target


def compute_feature_importance(df: pd.DataFrame) -> dict:
    """
    Compute feature importance using Random Forest and XGBoost.
    Returns importance scores for each feature from both models.
    """
    import logging
    logger = logging.getLogger(__name__)

    feature_cols = get_feature_columns(df)
    target = _create_signal_target(df)

    # Fill warmup NaNs (SMA200, 52-week, BB-120d), then sanitize any inf/remaining NaN.
    combined = df[feature_cols].copy().ffill().bfill()
    combined = combined.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    combined["target"] = target
    combined = combined.dropna()   # only drops rows where target is NaN

    logger.info(f"Feature importance: {len(combined)} rows, {len(feature_cols)} features")

    if len(combined) < 50:
        raise ValueError(
            f"Not enough data for feature importance: {len(combined)} rows "
            f"(need >= 50). Try a longer date range."
        )

    X = combined[feature_cols].values
    y_raw = combined["target"].values

    # Remap labels: Sell(-1)->0, Hold(0)->1, Buy(1)->2 for XGBoost
    label_map = {-1: 0, 0: 1, 1: 2}
    y = np.array([label_map.get(int(v), 1) for v in y_raw])

    # Standardize
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # ── Random Forest ──
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X_scaled, y)
    rf_importance = rf.feature_importances_

    # ── XGBoost ──
    xgb = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        eval_metric="mlogloss",
        objective="multi:softprob",
        num_class=3,
    )
    xgb.fit(X_scaled, y)
    xgb_importance = xgb.feature_importances_

    # Build results sorted by avg importance
    results = []
    for i, col in enumerate(feature_cols):
        avg = (float(rf_importance[i]) + float(xgb_importance[i])) / 2
        results.append({
            "feature": col,
            "random_forest": round(float(rf_importance[i]), 6),
            "xgboost": round(float(xgb_importance[i]), 6),
            "average": round(avg, 6),
        })

    results.sort(key=lambda x: x["average"], reverse=True)

    return {
        "features": results,
        "num_features": len(feature_cols),
        "num_samples": int(len(combined)),
        "target_distribution": {
            "buy": int((y_raw == 1).sum()),
            "hold": int((y_raw == 0).sum()),
            "sell": int((y_raw == -1).sum()),
        },
    }


# ─────────────────────────────────────────────
# PCA DIMENSIONALITY REDUCTION
# ─────────────────────────────────────────────

def compute_pca(
    df: pd.DataFrame,
    n_components: int = 5,
) -> dict:
    """
    Perform PCA on the indicator feature space.
    Returns: transformed data, explained variance, loadings.
    """
    feature_cols = get_feature_columns(df)
    # Fill warmup NaNs then sanitize inf/remaining NaN
    feature_df = df[feature_cols].ffill().bfill()
    feature_df = feature_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    feature_df = feature_df.dropna()

    if len(feature_df) < 50:
        raise ValueError(
            f"Not enough data for PCA: {len(feature_df)} rows (need >= 50). "
            f"Try a longer date range."
        )

    # Standardize
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(feature_df.values)

    # Fit PCA
    n_components = min(n_components, len(feature_cols), len(feature_df))
    pca = PCA(n_components=n_components)
    X_pca = pca.fit_transform(X_scaled)

    # Component loadings (which features contribute to each PC)
    loadings = []
    for i in range(n_components):
        component_loadings = []
        for j, col in enumerate(feature_cols):
            component_loadings.append({
                "feature": col,
                "loading": round(float(pca.components_[i, j]), 6),
            })
        # Sort by absolute loading
        component_loadings.sort(key=lambda x: abs(x["loading"]), reverse=True)
        loadings.append({
            "component": f"PC{i + 1}",
            "explained_variance_pct": round(float(pca.explained_variance_ratio_[i]) * 100, 2),
            "top_features": component_loadings[:5],
        })

    return {
        "n_components": n_components,
        "total_explained_variance_pct": round(float(pca.explained_variance_ratio_.sum()) * 100, 2),
        "explained_variance": [
            round(float(v) * 100, 2) for v in pca.explained_variance_ratio_
        ],
        "cumulative_variance": [
            round(float(v) * 100, 2)
            for v in np.cumsum(pca.explained_variance_ratio_)
        ],
        "components": loadings,
        "scatter_2d": {
            "pc1": [round(float(v), 4) for v in X_pca[:, 0]],
            "pc2": [round(float(v), 4) for v in X_pca[:, 1]] if n_components >= 2 else [],
            "dates": [str(d.date()) for d in feature_df.index],
        },
        "num_samples": int(len(feature_df)),
        "num_features": len(feature_cols),
    }


# ─────────────────────────────────────────────
# COMBINED PIPELINE
# ─────────────────────────────────────────────

async def generate_features_for_ticker(
    ticker: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    """
    Full pipeline: fetch data → clean → generate features.
    Returns DataFrame with OHLCV + all technical indicators.
    """
    df = await fetch_ohlcv(ticker, start_date=start_date, end_date=end_date)
    df, _ = handle_missing_data(df)
    features_df = generate_all_features(df)
    return features_df
