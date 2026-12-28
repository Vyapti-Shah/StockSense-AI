"""Pure pandas/numpy technical indicator computation engine."""
from typing import Dict, Any, List
import numpy as np
import pandas as pd


def compute_indicators_df(df: pd.DataFrame) -> pd.DataFrame:
    """Compute RSI(14), MACD(12,26,9), SMA(20,50,200), EMA(12,26), Bollinger Bands(20,2), Volatility(20d)."""
    out = df.copy()
    close = out["close"].astype(float)

    # Moving averages
    out["sma_20"] = close.rolling(20, min_periods=5).mean()
    out["sma_50"] = close.rolling(50, min_periods=10).mean()
    out["sma_200"] = close.rolling(200, min_periods=30).mean()
    out["ema_12"] = close.ewm(span=12, adjust=False).mean()
    out["ema_26"] = close.ewm(span=26, adjust=False).mean()

    # MACD
    out["macd"] = out["ema_12"] - out["ema_26"]
    out["macd_signal"] = out["macd"].ewm(span=9, adjust=False).mean()
    out["macd_hist"] = out["macd"] - out["macd_signal"]

    # RSI (Wilder smoothing)
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["rsi_14"] = 100 - (100 / (1 + rs))
    out["rsi_14"] = out["rsi_14"].fillna(50.0)

    # Bollinger Bands (20, 2)
    bb_mid = close.rolling(20, min_periods=5).mean()
    bb_std = close.rolling(20, min_periods=5).std(ddof=0)
    out["bb_middle"] = bb_mid
    out["bb_upper"] = bb_mid + 2 * bb_std
    out["bb_lower"] = bb_mid - 2 * bb_std

    # Annualized 20-day rolling volatility (%)
    log_ret = np.log(close / close.shift(1))
    out["volatility_20d"] = log_ret.rolling(20, min_periods=5).std() * np.sqrt(252) * 100.0
    out["volatility_60d"] = log_ret.rolling(60, min_periods=15).std() * np.sqrt(252) * 100.0

    # ATR (14)
    if {"high", "low"}.issubset(out.columns):
        tr1 = out["high"] - out["low"]
        tr2 = (out["high"] - close.shift(1)).abs()
        tr3 = (out["low"] - close.shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        out["atr_14"] = tr.rolling(14, min_periods=5).mean()
    else:
        out["atr_14"] = np.nan

    return out


def _safe_float(val, ndigits=2):
    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return None
    try:
        v = float(val)
        if np.isnan(v) or np.isinf(v):
            return None
        return round(v, ndigits)
    except Exception:
        return None


def analyze_technicals(df: pd.DataFrame) -> Dict[str, Any]:
    """Generate comprehensive technical summary, crossovers, support/resistance, and signals."""
    if df is None or len(df) < 15:
        return {"error": "Insufficient price history for technical analysis"}

    ind = compute_indicators_df(df)
    latest = ind.iloc[-1]
    prev = ind.iloc[-2] if len(ind) >= 2 else latest
    close = float(latest["close"])

    rsi = _safe_float(latest["rsi_14"])
    macd = _safe_float(latest["macd"], 3)
    macd_sig = _safe_float(latest["macd_signal"], 3)
    macd_hist = _safe_float(latest["macd_hist"], 3)
    sma20 = _safe_float(latest["sma_20"])
    sma50 = _safe_float(latest["sma_50"])
    sma200 = _safe_float(latest["sma_200"])
    ema12 = _safe_float(latest["ema_12"])
    ema26 = _safe_float(latest["ema_26"])
    bb_upper = _safe_float(latest["bb_upper"])
    bb_mid = _safe_float(latest["bb_middle"])
    bb_lower = _safe_float(latest["bb_lower"])
    vol20 = _safe_float(latest["volatility_20d"])
    vol60 = _safe_float(latest["volatility_60d"])
    atr14 = _safe_float(latest["atr_14"])

    # Support & Resistance using pivot highs/lows over recent 60 & 120 bars
    recent = ind.tail(90)
    recent_highs = recent["high"].astype(float)
    recent_lows = recent["low"].astype(float)
    r1 = float(recent_highs.quantile(0.92))
    r2 = float(recent_highs.max())
    s1 = float(recent_lows.quantile(0.08))
    s2 = float(recent_lows.min())

    # Classic Pivot Point from last bar
    pivot = (float(latest["high"]) + float(latest["low"]) + close) / 3.0

    # Signals & Crossovers
    signals: List[Dict[str, str]] = []
    bull_count = 0
    bear_count = 0

    if rsi is not None:
        if rsi < 30:
            signals.append({"indicator": "RSI (14)", "value": f"{rsi:.1f}", "signal": "Bullish", "note": "Oversold territory (<30); potential mean-reversion bounce."})
            bull_count += 1
        elif rsi > 70:
            signals.append({"indicator": "RSI (14)", "value": f"{rsi:.1f}", "signal": "Bearish", "note": "Overbought territory (>70); watch for pullback pressure."})
            bear_count += 1
        elif rsi >= 55:
            signals.append({"indicator": "RSI (14)", "value": f"{rsi:.1f}", "signal": "Bullish", "note": "Positive momentum above neutral 50 zone."})
            bull_count += 1
        elif rsi <= 45:
            signals.append({"indicator": "RSI (14)", "value": f"{rsi:.1f}", "signal": "Bearish", "note": "Subdued momentum below neutral 50 zone."})
            bear_count += 1
        else:
            signals.append({"indicator": "RSI (14)", "value": f"{rsi:.1f}", "signal": "Neutral", "note": "Balanced momentum near midpoint."})

    if macd is not None and macd_sig is not None:
        prev_diff = float(prev["macd"] - prev["macd_signal"])
        curr_diff = float(latest["macd"] - latest["macd_signal"])
        if prev_diff <= 0 and curr_diff > 0:
            signals.append({"indicator": "MACD", "value": f"{macd:.2f}", "signal": "Bullish", "note": "Fresh bullish MACD crossover above signal line."})
            bull_count += 2
        elif prev_diff >= 0 and curr_diff < 0:
            signals.append({"indicator": "MACD", "value": f"{macd:.2f}", "signal": "Bearish", "note": "Fresh bearish MACD crossover below signal line."})
            bear_count += 2
        elif curr_diff > 0:
            signals.append({"indicator": "MACD", "value": f"{macd:.2f}", "signal": "Bullish", "note": "MACD line remains above signal line."})
            bull_count += 1
        else:
            signals.append({"indicator": "MACD", "value": f"{macd:.2f}", "signal": "Bearish", "note": "MACD line remains below signal line."})
            bear_count += 1

    # Moving average position & Golden/Death Cross
    crossover = "None"
    if sma50 and sma200:
        if sma50 > sma200:
            crossover = "Golden Cross (SMA 50 > SMA 200)"
            signals.append({"indicator": "MA Cross", "value": f"50:{sma50:.0f} / 200:{sma200:.0f}", "signal": "Bullish", "note": "Long-term bullish regime (Golden Cross active)."})
            bull_count += 1
        else:
            crossover = "Death Cross (SMA 50 < SMA 200)"
            signals.append({"indicator": "MA Cross", "value": f"50:{sma50:.0f} / 200:{sma200:.0f}", "signal": "Bearish", "note": "Long-term cautious regime (Death Cross active)."})
            bear_count += 1

    for label, ma in [("SMA 20", sma20), ("SMA 50", sma50), ("EMA 12", ema12)]:
        if ma:
            if close >= ma:
                signals.append({"indicator": label, "value": f"₹{ma:,.2f}", "signal": "Bullish", "note": f"Price trading {((close/ma)-1)*100:+.1f}% above {label}."})
                bull_count += 1
            else:
                signals.append({"indicator": label, "value": f"₹{ma:,.2f}", "signal": "Bearish", "note": f"Price trading {((close/ma)-1)*100:+.1f}% below {label}."})
                bear_count += 1

    if bb_upper and bb_lower:
        if close >= bb_upper * 0.995:
            signals.append({"indicator": "Bollinger Bands", "value": "Upper Band", "signal": "Bearish", "note": "Price pressing upper band; statistically extended."})
            bear_count += 1
        elif close <= bb_lower * 1.005:
            signals.append({"indicator": "Bollinger Bands", "value": "Lower Band", "signal": "Bullish", "note": "Price near lower band; watch for demand support."})
            bull_count += 1
        else:
            pos = (close - bb_lower) / max(bb_upper - bb_lower, 1e-6) * 100
            signals.append({"indicator": "Bollinger Bands", "value": f"{pos:.0f}% width", "signal": "Neutral", "note": "Price fluctuating inside normal 2-sigma volatility channel."})

    if bull_count - bear_count >= 2:
        overall = "Bullish"
    elif bear_count - bull_count >= 2:
        overall = "Bearish"
    else:
        overall = "Neutral"

    tech_score = max(10, min(95, 50 + (bull_count - bear_count) * 8))

    # Return series tail for charting (last 180 points)
    tail = ind.tail(180)
    series = []
    for _, row in tail.iterrows():
        dt = row["date"]
        series.append({
            "date": dt.isoformat() if hasattr(dt, "isoformat") else str(dt),
            "close": _safe_float(row["close"]),
            "rsi_14": _safe_float(row["rsi_14"]),
            "macd": _safe_float(row["macd"], 3),
            "macd_signal": _safe_float(row["macd_signal"], 3),
            "macd_hist": _safe_float(row["macd_hist"], 3),
            "sma_20": _safe_float(row["sma_20"]),
            "sma_50": _safe_float(row["sma_50"]),
            "sma_200": _safe_float(row["sma_200"]),
            "bb_upper": _safe_float(row["bb_upper"]),
            "bb_lower": _safe_float(row["bb_lower"]),
            "volatility_20d": _safe_float(row["volatility_20d"]),
        })

    return {
        "latest_price": _safe_float(close),
        "rsi_14": rsi,
        "macd": macd,
        "macd_signal": macd_sig,
        "macd_hist": macd_hist,
        "sma_20": sma20,
        "sma_50": sma50,
        "sma_200": sma200,
        "ema_12": ema12,
        "ema_26": ema26,
        "bb_upper": bb_upper,
        "bb_middle": bb_mid,
        "bb_lower": bb_lower,
        "volatility_20d": vol20,
        "volatility_60d": vol60,
        "atr_14": atr14,
        "crossover": crossover,
        "support_levels": [round(s1, 2), round(s2, 2)],
        "resistance_levels": [round(r1, 2), round(r2, 2)],
        "pivot_point": round(pivot, 2),
        "overall_signal": overall,
        "bullish_signals": bull_count,
        "bearish_signals": bear_count,
        "technical_score": tech_score,
        "signals": signals,
        "series": series,
    }
