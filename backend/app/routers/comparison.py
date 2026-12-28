from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import pandas as pd
from app.database import get_db
from app.models import NewsArticle, Company
from app.schemas import CompareRequest
from app.services.market_data import ensure_company, get_prices_df, serialize_company

router = APIRouter(prefix="/api/comparison", tags=["Comparison"])


@router.post("")
def compare_stocks(payload: CompareRequest, db: Session = Depends(get_db)):
    period = payload.period.lower() if payload.period.lower() in ("1m", "6m", "1y", "3y", "5y") else "1y"
    companies_data = []
    perf_frames = {}

    for raw_sym in payload.symbols[:6]:
        c = ensure_company(db, raw_sym)
        if not c:
            continue
        df = get_prices_df(db, c.symbol, period)
        ret_pct = None
        if len(df) > 2:
            ret_pct = round((float(df.iloc[-1]["close"]) / float(df.iloc[0]["close"]) - 1.0) * 100.0, 2)
            norm = (df.set_index("date")["close"] / float(df.iloc[0]["close"]) - 1.0) * 100.0
            perf_frames[c.short_symbol] = norm

        # News sentiment score for company
        arts = db.query(NewsArticle).filter(NewsArticle.symbol == c.symbol).all()
        sent_avg = 0.0
        sent_label = "Neutral"
        if arts:
            scores = [a.sentiment.score for a in arts if a.sentiment]
            if scores:
                sent_avg = round(sum(scores) / len(scores), 2)
                sent_label = "Positive" if sent_avg > 0.12 else ("Negative" if sent_avg < -0.12 else "Neutral")

        item = serialize_company(c)
        item["period_return_pct"] = ret_pct
        item["sentiment_score"] = sent_avg
        item["sentiment_label"] = sent_label
        companies_data.append(item)

    if len(companies_data) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 valid companies to compare")

    # Compute relative scorecard (each metric winner gets +1 point)
    metrics_score_rules = [
        ("revenue_growth", True),
        ("earnings_growth", True),
        ("roe", True),
        ("roce", True),
        ("net_profit_margin", True),
        ("pe_ratio", False),
        ("pb_ratio", False),
        ("debt_to_equity", False),
        ("period_return_pct", True),
    ]
    scores = {c["short_symbol"]: 0 for c in companies_data}
    for field, higher_better in metrics_score_rules:
        valid = [c for c in companies_data if c.get(field) is not None and (field != "pe_ratio" or c[field] > 0)]
        if len(valid) < 2:
            continue
        winner = max(valid, key=lambda x: x[field]) if higher_better else min(valid, key=lambda x: x[field])
        scores[winner["short_symbol"]] += 1

    for c in companies_data:
        c["comparison_score"] = scores[c["short_symbol"]]

    # Normalized chart series
    chart_series = []
    if perf_frames:
        merged = pd.DataFrame(perf_frames).ffill().dropna(how="all")
        for dt, row in merged.tail(180).iterrows():
            pt = {"date": dt.isoformat() if hasattr(dt, "isoformat") else str(dt)}
            for col in merged.columns:
                val = row[col]
                pt[col] = round(float(val), 2) if pd.notna(val) else None
            chart_series.append(pt)

    # AI Comparative Narrative
    a, b = companies_data[0], companies_data[1]
    insights = []
    if a.get("revenue_growth") is not None and b.get("revenue_growth") is not None:
        w = a if a["revenue_growth"] >= b["revenue_growth"] else b
        insights.append(f"**Stronger Revenue Growth:** {w['short_symbol']} ({w['revenue_growth']:+.1f}% vs {a['revenue_growth'] if w is b else b['revenue_growth']:+.1f}%).")
    if a.get("roe") is not None and b.get("roe") is not None:
        w = a if a["roe"] >= b["roe"] else b
        insights.append(f"**Better Profitability (ROE):** {w['short_symbol']} leads at {w['roe']:.1f}% vs {a['roe'] if w is b else b['roe']:.1f}%.")
    if a.get("debt_to_equity") is not None and b.get("debt_to_equity") is not None:
        hi = a if a["debt_to_equity"] >= b["debt_to_equity"] else b
        insights.append(f"**Higher Leverage:** {hi['short_symbol']} carries higher Debt/Equity ({hi['debt_to_equity']:.2f}x vs {a['debt_to_equity'] if hi is b else b['debt_to_equity']:.2f}x).")
    if a.get("pe_ratio") is not None and b.get("pe_ratio") is not None:
        exp = a if a["pe_ratio"] >= b["pe_ratio"] else b
        insights.append(f"**More Expensive Valuation:** {exp['short_symbol']} trades at {exp['pe_ratio']:.1f}x P/E vs {a['pe_ratio'] if exp is b else b['pe_ratio']:.1f}x.")
    if a.get("period_return_pct") is not None and b.get("period_return_pct") is not None:
        w = a if a["period_return_pct"] >= b["period_return_pct"] else b
        insights.append(f"**{period.upper()} Return Leader:** {w['short_symbol']} delivered {w['period_return_pct']:+.1f}%.")

    # Sector peer matrix table (all tracked stocks in same sector as primary company)
    peers = db.query(Company).filter(Company.sector == a["sector"], ~Company.symbol.startswith("^")).all()
    peer_matrix = [serialize_company(p) for p in peers]

    return {
        "period": period,
        "companies": companies_data,
        "performance_series": chart_series,
        "ai_insights": insights,
        "peer_matrix": peer_matrix,
    }
