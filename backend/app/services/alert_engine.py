"""Smart Compound Price, Technical, Volume, News & Sentiment Alert Engine.
Supports single rules AND multi-condition AND/OR rules like:
  "If TCS falls below ₹3,000 and negative news sentiment increases, notify me."
"""
import json
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models import Company, NewsArticle, PriceAlert, AlertNotification, User
from app.services.market_data import normalize_symbol, get_prices_df
from app.services.indicators import analyze_technicals
from app.services.ai_agent import _extract_symbols

CONDITION_LABELS = {
    "PRICE_ABOVE": "Price crosses above ₹",
    "PRICE_BELOW": "Price drops below ₹",
    "RSI_ABOVE": "RSI(14) rises above",
    "RSI_BELOW": "RSI(14) drops below",
    "VOLUME_SPIKE": "Volume ≥ Nx 20D avg",
    "IMPORTANT_NEWS": "New important company news",
    "EARNINGS_ANNOUNCED": "Financial results / earnings announced",
    "SENTIMENT_NEGATIVE": "Negative news sentiment active",
    "SENTIMENT_POSITIVE": "Positive news sentiment active",
    "SENTIMENT_SHIFT": "News sentiment shift",
}


def parse_nl_alert(text: str, default_symbol: str = "TCS.NS") -> Dict[str, Any]:
    """Parse a plain-English alert description into a structured compound rule."""
    low = (text or "").lower()
    syms = _extract_symbols(text, default_symbol)
    symbol = syms[0] if syms else normalize_symbol(default_symbol)
    logic_op = "OR" if re.search(r"\b(or|either)\b", low) else "AND"
    conditions: List[Dict[str, Any]] = []

    # Price below / falls below / drops below
    m_below = re.search(r"(?:below|under|drops?\s*below|falls?\s*below|less\s*than|<=?)\s*₹?\s*([\d,]+(?:\.\d+)?)", low)
    if m_below and "rsi" not in low[max(0, m_below.start() - 12):m_below.start()]:
        conditions.append({"type": "PRICE_BELOW", "threshold": float(m_below.group(1).replace(",", ""))})

    # Price above / crosses above
    m_above = re.search(r"(?:above|over|crosses?\s*above|rises?\s*above|greater\s*than|>=?)\s*₹?\s*([\d,]+(?:\.\d+)?)", low)
    if m_above and "rsi" not in low[max(0, m_above.start() - 12):m_above.start()]:
        conditions.append({"type": "PRICE_ABOVE", "threshold": float(m_above.group(1).replace(",", ""))})

    # RSI thresholds
    m_rsi_b = re.search(r"rsi\s*(?:below|under|drops?\s*below|falls?\s*below|<|<=)\s*(\d+(?:\.\d+)?)", low)
    if m_rsi_b:
        conditions.append({"type": "RSI_BELOW", "threshold": float(m_rsi_b.group(1))})
    m_rsi_a = re.search(r"rsi\s*(?:above|over|crosses?\s*above|>|>=)\s*(\d+(?:\.\d+)?)", low)
    if m_rsi_a:
        conditions.append({"type": "RSI_ABOVE", "threshold": float(m_rsi_a.group(1))})

    # Volume spike
    if "volume" in low:
        m_vol = re.search(r"(\d+(?:\.\d+)?)\s*x", low)
        conditions.append({"type": "VOLUME_SPIKE", "threshold": float(m_vol.group(1)) if m_vol else 1.5})

    # Earnings / financial results
    if any(k in low for k in ("result", "earnings", "quarterly", "q1", "q2", "q3", "q4", "financial results")):
        conditions.append({"type": "EARNINGS_ANNOUNCED", "threshold": 1.0})

    # Sentiment conditions
    if "negative" in low and ("sentiment" in low or "news" in low):
        conditions.append({"type": "SENTIMENT_NEGATIVE", "threshold": 1.0})
    elif "positive" in low and ("sentiment" in low or "news" in low):
        conditions.append({"type": "SENTIMENT_POSITIVE", "threshold": 1.0})
    elif "sentiment" in low:
        conditions.append({"type": "SENTIMENT_SHIFT", "threshold": 0.2})

    # General important news
    if ("important" in low or "new" in low or "breaking" in low) and "news" in low and not any(c["type"].startswith("SENTIMENT_") for c in conditions):
        conditions.append({"type": "IMPORTANT_NEWS", "threshold": 1.0})

    if not conditions:
        conditions.append({"type": "PRICE_BELOW", "threshold": 1000.0})

    return {
        "symbol": symbol,
        "short_symbol": symbol.replace(".NS", ""),
        "logic_op": logic_op,
        "conditions": conditions,
        "message": text.strip()[:240],
    }


def _evaluate_condition(cond: Dict[str, Any], comp: Optional[Company], tech: dict, vol_ratio: float, news_rows: List[NewsArticle]) -> Dict[str, Any]:
    ctype = str(cond.get("type", "PRICE_ABOVE")).upper()
    thresh = float(cond.get("threshold", 0.0))
    ltp = float(comp.last_price) if (comp and comp.last_price is not None) else None
    rsi = tech.get("rsi_14")
    neg_count = sum(1 for n in news_rows if n.sentiment and n.sentiment.label == "Negative")
    pos_count = sum(1 for n in news_rows if n.sentiment and n.sentiment.label == "Positive")
    avg_score = round(sum(n.sentiment.score for n in news_rows if n.sentiment) / len(news_rows), 2) if news_rows else 0.0
    earnings_hits = [n for n in news_rows if "earning" in (n.event_type or "").lower() or "result" in (n.title or "").lower()]
    important_hits = [n for n in news_rows if n.sentiment and n.sentiment.confidence >= 0.7]

    matched = False
    observed = "N/A"
    detail = ""
    severity = "info"

    if ctype == "PRICE_ABOVE" and ltp is not None:
        matched = ltp >= thresh
        observed = f"₹{ltp:,.2f}"
        detail = f"CMP ₹{ltp:,.2f} vs target ≥ ₹{thresh:,.2f}"
        severity = "bullish"
    elif ctype == "PRICE_BELOW" and ltp is not None:
        matched = ltp <= thresh
        observed = f"₹{ltp:,.2f}"
        detail = f"CMP ₹{ltp:,.2f} vs target ≤ ₹{thresh:,.2f}"
        severity = "bearish"
    elif ctype == "RSI_ABOVE" and rsi is not None:
        matched = rsi >= thresh
        observed = f"RSI {rsi:.1f}"
        detail = f"RSI(14) {rsi:.1f} vs ≥ {thresh:.1f}"
        severity = "warning"
    elif ctype == "RSI_BELOW" and rsi is not None:
        matched = rsi <= thresh
        observed = f"RSI {rsi:.1f}"
        detail = f"RSI(14) {rsi:.1f} vs ≤ {thresh:.1f}"
        severity = "bullish"
    elif ctype == "VOLUME_SPIKE":
        matched = vol_ratio >= thresh
        observed = f"{vol_ratio:.2f}x"
        detail = f"Volume {vol_ratio:.2f}x 20D avg (target ≥ {thresh:.2f}x)"
        severity = "warning"
    elif ctype == "IMPORTANT_NEWS":
        matched = len(important_hits) >= max(1, int(thresh))
        observed = f"{len(important_hits)} articles"
        detail = important_hits[0].title[:75] if important_hits else "No high-confidence news cached"
        severity = "info"
    elif ctype == "EARNINGS_ANNOUNCED":
        matched = len(earnings_hits) >= 1
        observed = f"{len(earnings_hits)} filings/news"
        detail = earnings_hits[0].title[:75] if earnings_hits else "No earnings announcement detected"
        severity = "bullish"
    elif ctype == "SENTIMENT_NEGATIVE":
        matched = neg_count >= max(1, int(thresh))
        observed = f"{neg_count} negative (avg {avg_score:+.2f})"
        detail = f"{neg_count}/{len(news_rows)} cached articles carry negative tone"
        severity = "bearish"
    elif ctype == "SENTIMENT_POSITIVE":
        matched = pos_count >= max(1, int(thresh))
        observed = f"{pos_count} positive (avg {avg_score:+.2f})"
        detail = f"{pos_count}/{len(news_rows)} cached articles carry positive tone"
        severity = "bullish"
    elif ctype == "SENTIMENT_SHIFT":
        matched = abs(avg_score) >= thresh
        observed = f"avg {avg_score:+.2f}"
        detail = f"Sentiment polarity {avg_score:+.2f} (threshold ±{thresh:.2f})"
        severity = "bearish" if avg_score < 0 else "bullish"

    return {
        "type": ctype,
        "label": CONDITION_LABELS.get(ctype, ctype),
        "threshold": thresh,
        "observed": observed,
        "matched": bool(matched),
        "detail": detail,
        "severity": severity,
    }


def evaluate_alert_rule(db: Session, alert: PriceAlert, create_notification: bool = True) -> Dict[str, Any]:
    comp = db.query(Company).filter(Company.symbol == alert.symbol).first()
    df = get_prices_df(db, alert.symbol, "6m")
    tech = analyze_technicals(df) if len(df) >= 20 else {}
    vol_ratio = 1.0
    if not df.empty and len(df) >= 5:
        avg_v = float(df["volume"].tail(20).mean() or 1.0)
        vol_ratio = float(df.iloc[-1]["volume"] or 0.0) / max(avg_v, 1.0)
    news_rows = (
        db.query(NewsArticle)
        .filter(NewsArticle.symbol == alert.symbol)
        .order_by(NewsArticle.published_at.desc())
        .limit(10)
        .all()
    )

    try:
        conds = json.loads(alert.conditions_json or "[]")
    except Exception:
        conds = []
    if not conds:
        conds = [{"type": alert.alert_type, "threshold": alert.threshold}]

    results = [_evaluate_condition(c, comp, tech, vol_ratio, news_rows) for c in conds]
    logic = (alert.logic_op or "AND").upper()
    satisfied = any(r["matched"] for r in results) if logic == "OR" else all(r["matched"] for r in results)

    newly_triggered = False
    if satisfied and not alert.triggered:
        alert.triggered = True
        alert.triggered_at = datetime.utcnow()
        newly_triggered = True
        if create_notification:
            short = alert.symbol.replace(".NS", "")
            badge = " · ".join(f"{r['observed']}" for r in results[:2])
            sev = "bearish" if any(r["severity"] == "bearish" and r["matched"] for r in results) else (
                "bullish" if any(r["severity"] == "bullish" and r["matched"] for r in results) else "warning"
            )
            title = f"{short}: {alert.message or (results[0]['label'] + ' triggered')}"
            summary = f"[{logic}] " + " | ".join(r["detail"] for r in results)
            db.add(AlertNotification(
                user_id=alert.user_id,
                alert_id=alert.id,
                symbol=alert.symbol,
                title=title[:250],
                summary=summary[:500],
                metric_badge=badge[:115],
                severity=sev,
                is_read=False,
                triggered_at=datetime.utcnow(),
            ))

    alert.last_result_json = json.dumps(results)
    alert.last_evaluated_at = datetime.utcnow()
    db.commit()

    return {
        "id": alert.id,
        "symbol": alert.symbol,
        "short_symbol": alert.symbol.replace(".NS", ""),
        "alert_type": alert.alert_type,
        "logic_op": logic,
        "threshold": alert.threshold,
        "conditions": conds,
        "evaluation": results,
        "satisfied": satisfied,
        "triggered": bool(alert.triggered),
        "newly_triggered": newly_triggered,
        "message": alert.message,
        "current_price": comp.last_price if comp else None,
        "day_change": comp.day_change if comp else None,
        "day_change_pct": comp.day_change_pct if comp else None,
        "last_evaluated_at": alert.last_evaluated_at.isoformat() if alert.last_evaluated_at else None,
        "triggered_at": alert.triggered_at.isoformat() if alert.triggered_at else None,
    }


def scan_all_user_alerts(db: Session, user_id: Optional[int] = None) -> Dict[str, Any]:
    q = db.query(PriceAlert).filter(PriceAlert.is_active == True)
    if user_id is not None:
        q = q.filter(PriceAlert.user_id == user_id)
    rules = q.all()
    evaluated = [evaluate_alert_rule(db, r, create_notification=True) for r in rules]
    new_cnt = sum(1 for e in evaluated if e["newly_triggered"])
    return {
        "scanned": len(evaluated),
        "newly_triggered": new_cnt,
        "rules": evaluated,
        "scanned_at": datetime.utcnow().isoformat(),
    }
