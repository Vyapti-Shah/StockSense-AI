"""Unusual Market Activity Detector using Isolation Forest + Statistical Z-Score anomalies."""
from typing import Dict, Any, List
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df: pd.DataFrame, lookback: int = 180) -> Dict[str, Any]:
    if df is None or len(df) < 40:
        return {"symbol_anomalies": [], "summary": "Insufficient history for anomaly detection.", "anomaly_count": 0, "latest_alert": False}

    work = df.tail(lookback).copy().reset_index(drop=True)
    close = work["close"].astype(float)
    volume = work["volume"].astype(float).replace(0, np.nan).ffill().fillna(1.0)
    high = work["high"].astype(float)
    low = work["low"].astype(float)

    work["ret"] = close.pct_change().fillna(0.0) * 100.0
    work["vol_ratio"] = volume / volume.rolling(20, min_periods=5).mean().replace(0, np.nan)
    work["vol_ratio"] = work["vol_ratio"].fillna(1.0)
    work["range_pct"] = ((high - low) / close.replace(0, np.nan) * 100.0).fillna(0.0)

    ret_mean, ret_std = work["ret"].mean(), max(work["ret"].std(), 1e-4)
    work["ret_z"] = (work["ret"] - ret_mean) / ret_std
    vol_mean, vol_std = work["vol_ratio"].mean(), max(work["vol_ratio"].std(), 1e-4)
    work["vol_z"] = (work["vol_ratio"] - vol_mean) / vol_std

    feats = work[["ret", "vol_ratio", "range_pct"]].fillna(0.0).values
    iso = IsolationForest(n_estimators=100, contamination=0.06, random_state=42)
    preds = iso.fit_predict(feats)
    scores = iso.decision_function(feats)
    work["iso_flag"] = preds == -1
    work["iso_score"] = scores

    events: List[Dict[str, Any]] = []
    for _, row in work.iterrows():
        is_anom = bool(row["iso_flag"]) or abs(float(row["ret_z"])) >= 2.5 or float(row["vol_z"]) >= 2.5
        if not is_anom:
            continue
        reasons = []
        if abs(float(row["ret_z"])) >= 2.2:
            direction = "surge" if row["ret"] > 0 else "drop"
            reasons.append(f"Unusual price {direction} ({row['ret']:+.2f}%, z={row['ret_z']:.1f})")
        if float(row["vol_ratio"]) >= 1.9:
            reasons.append(f"Volume spike ({row['vol_ratio']:.1f}x 20d avg)")
        if float(row["range_pct"]) >= work["range_pct"].quantile(0.94):
            reasons.append(f"Abnormal intraday volatility ({row['range_pct']:.1f}% range)")
        if not reasons:
            reasons.append("Multivariate outlier flagged by Isolation Forest")

        severity = "High" if (abs(row["ret_z"]) >= 3.0 or row["vol_ratio"] >= 3.0) else "Medium"
        dt = row["date"]
        events.append({
            "date": dt.isoformat() if hasattr(dt, "isoformat") else str(dt),
            "close": round(float(row["close"]), 2),
            "return_pct": round(float(row["ret"]), 2),
            "volume": int(row["volume"]),
            "volume_ratio": round(float(row["vol_ratio"]), 2),
            "range_pct": round(float(row["range_pct"]), 2),
            "severity": severity,
            "reason": "; ".join(reasons),
            "anomaly_score": round(float(-row["iso_score"]), 3),
        })

    events.sort(key=lambda x: x["date"], reverse=True)
    latest_date = work.iloc[-1]["date"]
    latest_date_str = latest_date.isoformat() if hasattr(latest_date, "isoformat") else str(latest_date)
    recent_5 = [e for e in events if e["date"] >= (work.iloc[max(0, len(work)-5)]["date"].isoformat() if hasattr(work.iloc[max(0, len(work)-5)]["date"], "isoformat") else "")]

    summary = (
        f"Isolation Forest & Z-score scan detected {len(events)} unusual trading sessions in the last {len(work)} days."
    )
    if recent_5:
        summary += f" {len(recent_5)} occurred within the past 5 trading days ({recent_5[0]['reason']})."
    else:
        summary += f" No extreme anomaly triggered on the latest session ({latest_date_str})."

    return {
        "anomaly_count": len(events),
        "latest_alert": len(recent_5) > 0,
        "summary": summary,
        "events": events[:15],
    }
