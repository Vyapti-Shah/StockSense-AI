from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database import get_db
from app.config import INDICES, DEFAULT_STOCK_UNIVERSE
from app.models import Company, NewsArticle
from app.services.market_data import (
    normalize_symbol, ensure_company, sync_company_from_yfinance,
    get_intraday_or_history, serialize_company, get_prices_df,
)
from app.services.indicators import analyze_technicals
from app.services.fundamentals import compute_fundamental_analysis
from app.services.upstox_client import UpstoxClient

router = APIRouter(prefix="/api/market", tags=["Market"])


@router.get("/overview")
def get_market_overview(db: Session = Depends(get_db)):
    indices_out = []
    for idx in INDICES:
        c = db.query(Company).filter(Company.symbol == idx["symbol"]).first()
        if c:
            df = get_prices_df(db, idx["symbol"], "1m")
            spark = [round(float(x), 2) for x in df["close"].tail(20).tolist()] if not df.empty else []
            indices_out.append({
                "symbol": c.symbol,
                "short": c.short_symbol,
                "name": idx["name"],
                "last_price": c.last_price,
                "day_change": c.day_change,
                "day_change_pct": c.day_change_pct,
                "day_high": c.day_high,
                "day_low": c.day_low,
                "sparkline": spark,
            })

    stocks = db.query(Company).filter(~Company.symbol.startswith("^"), Company.last_price.isnot(None)).all()
    ser = [serialize_company(s) for s in stocks]
    with_pct = [s for s in ser if s.get("day_change_pct") is not None]
    gainers = sorted(with_pct, key=lambda x: x["day_change_pct"], reverse=True)[:5]
    losers = sorted(with_pct, key=lambda x: x["day_change_pct"])[:5]
    most_active = sorted([s for s in ser if s.get("volume")], key=lambda x: x["volume"], reverse=True)[:5]

    return {
        "indices": indices_out,
        "ticker_tape": [
            {
                "symbol": s["symbol"],
                "short": s["short_symbol"],
                "price": s["last_price"],
                "change_pct": s["day_change_pct"],
            }
            for s in ser
        ],
        "stocks": ser,
        "top_gainers": gainers,
        "top_losers": losers,
        "most_active": most_active,
        "providers": {
            "primary": "Yahoo Finance (yfinance)",
            "upstox": UpstoxClient().status(),
        },
        "total_stocks": len(ser),
    }


@router.get("/search")
def search_stocks(q: str = Query("", min_length=0), db: Session = Depends(get_db)):
    query = q.strip()
    if not query:
        rows = db.query(Company).filter(~Company.symbol.startswith("^")).limit(25).all()
        return [serialize_company(r) for r in rows]
    like = f"%{query}%"
    rows = (
        db.query(Company)
        .filter(
            or_(
                Company.symbol.ilike(like),
                Company.short_symbol.ilike(like),
                Company.name.ilike(like),
                Company.sector.ilike(like),
            )
        )
        .limit(20)
        .all()
    )
    return [serialize_company(r) for r in rows]


@router.get("/stock/{symbol}")
def get_stock_detail(symbol: str, db: Session = Depends(get_db)):
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail=f"Stock '{symbol}' not found")
    data = serialize_company(c)
    df_1y = get_prices_df(db, c.symbol, "1y")
    df_3m = get_prices_df(db, c.symbol, "3m")
    tech = analyze_technicals(df_1y) if not df_1y.empty else {}
    fa = compute_fundamental_analysis(db, c) if not c.symbol.startswith("^") else None
    news = (
        db.query(NewsArticle)
        .filter(NewsArticle.symbol == c.symbol)
        .order_by(NewsArticle.published_at.desc())
        .limit(4)
        .all()
    )
    if not news:
        news = db.query(NewsArticle).order_by(NewsArticle.published_at.desc()).limit(3).all()

    data["sparkline"] = [round(float(x), 2) for x in df_3m["close"].tail(28).tolist()] if not df_3m.empty else []
    data["volatility_20d"] = tech.get("volatility_20d")
    data["volatility_60d"] = tech.get("volatility_60d")
    data["rsi_14"] = tech.get("rsi_14")
    data["overall_signal"] = tech.get("overall_signal", "Neutral")
    data["health_radar"] = fa["health_radar"] if fa else []
    data["health_label"] = fa["health_label"] if fa else "Benchmark"
    data["sector_score"] = fa["sector_score"] if fa else 50
    data["ai_insights"] = [
        {
            "title": n.title,
            "summary": n.ai_summary or n.summary,
            "source": n.source,
            "url": n.url,
            "published_at": n.published_at.isoformat() if n.published_at else None,
            "sentiment": n.sentiment.label if n.sentiment else "Neutral",
            "confidence": round((n.sentiment.confidence if n.sentiment else 0.6) * 100),
        }
        for n in news
    ]
    return data


@router.get("/history/{symbol}")
def get_stock_history(symbol: str, period: str = "1y", db: Session = Depends(get_db)):
    sym = normalize_symbol(symbol)
    c = ensure_company(db, sym)
    if not c:
        raise HTTPException(status_code=404, detail="Stock not found")
    candles = get_intraday_or_history(db, sym, period)
    return {"symbol": sym, "period": period, "candles": candles}


@router.post("/refresh/{symbol}")
def refresh_stock(symbol: str, db: Session = Depends(get_db)):
    sym = normalize_symbol(symbol)
    meta = next((x for x in DEFAULT_STOCK_UNIVERSE if x["symbol"] == sym), None)
    if not meta:
        meta = {"symbol": sym, "short": sym.replace(".NS", ""), "name": sym, "sector": "Diversified", "industry": "Equity", "exchange": "NSE"}
    c = sync_company_from_yfinance(db, meta, period="2y", include_financials=not sym.startswith("^"))
    if not c:
        raise HTTPException(status_code=500, detail="Failed to refresh stock data")
    return serialize_company(c)
