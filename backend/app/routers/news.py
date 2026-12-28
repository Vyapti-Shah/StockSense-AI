import json
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import NewsArticle, NewsSentiment, EconomicEvent, Company
from app.services.market_data import normalize_symbol
from app.services.sentiment_nlp import (
    fetch_google_news_rss, analyze_sentiment_text,
    detect_event_type, extract_entities_and_tags, generate_ai_summary,
)

router = APIRouter(prefix="/api/news", tags=["News"])


def _serialize_article(a: NewsArticle) -> dict:
    s = a.sentiment
    try:
        entities = json.loads(a.entities_json or "[]")
    except Exception:
        entities = []
    try:
        tags = json.loads(a.tags_json or "[]")
    except Exception:
        tags = []
    return {
        "id": a.id,
        "symbol": a.symbol,
        "title": a.title,
        "summary": a.summary,
        "ai_summary": a.ai_summary or a.summary,
        "source": a.source,
        "url": a.url,
        "published_at": a.published_at.isoformat() if a.published_at else None,
        "event_type": a.event_type,
        "entities": entities,
        "tags": tags,
        "sentiment": {
            "label": s.label if s else "Neutral",
            "score": s.score if s else 0.0,
            "confidence": s.confidence if s else 0.55,
            "model_name": s.model_name if s else "FinBERT-Domain-Lexicon-v2",
            "market_relevance": s.market_relevance if s else "",
        },
    }


def _compute_stats(articles: list) -> dict:
    total = len(articles)
    pos = sum(1 for a in articles if a["sentiment"]["label"] == "Positive")
    neu = sum(1 for a in articles if a["sentiment"]["label"] == "Neutral")
    neg = sum(1 for a in articles if a["sentiment"]["label"] == "Negative")
    avg_score = round(sum(a["sentiment"]["score"] for a in articles) / total, 3) if total else 0.0
    bias = "Bullish" if pos > neg else ("Bearish" if neg > pos else "Neutral")
    return {
        "total": total,
        "positive": pos,
        "neutral": neu,
        "negative": neg,
        "positive_pct": round(pos / total * 100, 1) if total else 0,
        "neutral_pct": round(neu / total * 100, 1) if total else 0,
        "negative_pct": round(neg / total * 100, 1) if total else 0,
        "avg_score": avg_score,
        "bias": bias,
    }


@router.get("")
def get_news(
    symbol: Optional[str] = Query(None),
    sentiment: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(NewsArticle).order_by(NewsArticle.published_at.desc())
    sym_norm = None
    if symbol and symbol.upper() not in ("ALL", "MARKET"):
        sym_norm = normalize_symbol(symbol)
        q = q.filter(NewsArticle.symbol == sym_norm)
    rows = q.limit(limit * 2).all()
    items = [_serialize_article(r) for r in rows]
    stats = _compute_stats(items)
    if sentiment and sentiment.capitalize() in ("Positive", "Neutral", "Negative"):
        items = [i for i in items if i["sentiment"]["label"] == sentiment.capitalize()]
    return {
        "symbol": sym_norm or "MARKET",
        "stats": stats,
        "articles": items[:limit],
    }


@router.post("/analyze/{symbol}")
def fetch_and_analyze_news(symbol: str, db: Session = Depends(get_db)):
    if symbol.upper() in ("ALL", "MARKET"):
        sym = "MARKET"
        query = "Indian stock market NIFTY SENSEX RBI economy"
    else:
        sym = normalize_symbol(symbol)
        comp = db.query(Company).filter(Company.symbol == sym).first()
        name = comp.name.replace(" Ltd", "") if comp else sym.replace(".NS", "")
        query = f"{name} share price NSE stock news"

    fetched = fetch_google_news_rss(query, max_items=10)
    added = 0
    for item in fetched:
        if db.query(NewsArticle).filter(NewsArticle.url == item["url"]).first():
            continue
        combined_text = f"{item['title']}. {item['summary']}"
        sent = analyze_sentiment_text(combined_text)
        ev_type = detect_event_type(combined_text)
        entities, tags = extract_entities_and_tags(combined_text, sym if sym != "MARKET" else "")
        ai_sum = generate_ai_summary(item["title"], item["summary"], sent["label"], ev_type)

        art = NewsArticle(
            symbol=sym,
            title=item["title"],
            summary=item["summary"],
            ai_summary=ai_sum,
            source=item["source"],
            url=item["url"],
            published_at=item["published_at"],
            event_type=ev_type,
            entities_json=json.dumps(entities),
            tags_json=json.dumps(tags),
        )
        db.add(art)
        db.flush()
        db.add(NewsSentiment(
            article_id=art.id,
            label=sent["label"],
            score=sent["score"],
            confidence=sent["confidence"],
            model_name=sent["model_name"],
            market_relevance=sent["market_relevance"],
        ))
        added += 1
    db.commit()

    rows = (
        db.query(NewsArticle)
        .filter(NewsArticle.symbol == sym)
        .order_by(NewsArticle.published_at.desc())
        .limit(20)
        .all()
    )
    items = [_serialize_article(r) for r in rows]
    return {
        "symbol": sym,
        "newly_fetched": added,
        "stats": _compute_stats(items),
        "articles": items,
    }


@router.get("/events")
def get_economic_events(db: Session = Depends(get_db)):
    rows = db.query(EconomicEvent).order_by(EconomicEvent.event_date.asc()).all()
    return [
        {
            "id": e.id,
            "title": e.title,
            "category": e.category,
            "event_date": e.event_date.isoformat(),
            "impact": e.impact,
            "summary": e.summary,
            "affected_sectors": json.loads(e.affected_sectors_json or "[]"),
            "source": e.source,
        }
        for e in rows
    ]
