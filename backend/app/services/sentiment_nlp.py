"""Financial News NLP, FinBERT adapter (with calibrated domain fallback), NER, Event Detection & Summarizer."""
import html
import re
import json
from typing import Dict, Any, List, Tuple
from datetime import datetime
from urllib.parse import quote_plus
import feedparser
from app.config import USE_HF_FINBERT, DEFAULT_STOCK_UNIVERSE

_hf_pipeline = None
_hf_attempted = False

POSITIVE_TERMS = {
    "surge": 2.0, "surges": 2.0, "surged": 2.0, "soar": 2.2, "soars": 2.2, "rally": 1.8, "rallies": 1.8,
    "gain": 1.3, "gains": 1.3, "jump": 1.6, "jumps": 1.6, "jumped": 1.6, "rise": 1.1, "rises": 1.1,
    "beat": 2.1, "beats": 2.1, "outperform": 1.9, "upgrade": 2.0, "upgraded": 2.0, "buy": 1.4,
    "bullish": 2.2, "record": 1.5, "strong": 1.4, "growth": 1.3, "profit": 1.2, "expansion": 1.4,
    "breakout": 1.8, "robust": 1.6, "boost": 1.5, "boosts": 1.5, "optimistic": 1.6, "dividend": 1.1,
    "order": 0.9, "win": 1.5, "wins": 1.5, "deal": 1.0, "partnership": 1.1, "approval": 1.7,
    "approved": 1.6, "recovery": 1.5, "high": 0.9, "highs": 1.2, "accelerate": 1.5, "positive": 1.5,
    "momentum": 1.2, "healthy": 1.3, "upside": 1.6, "rebound": 1.5, "inflow": 1.4, "inflows": 1.4,
}

NEGATIVE_TERMS = {
    "fall": -1.4, "falls": -1.4, "fell": -1.5, "drop": -1.6, "drops": -1.6, "plunge": -2.4, "plunges": -2.4,
    "slump": -2.1, "slumps": -2.1, "sink": -2.0, "loss": -1.8, "losses": -1.9, "miss": -2.0, "misses": -2.0,
    "downgrade": -2.2, "downgraded": -2.2, "sell": -1.5, "bearish": -2.2, "weak": -1.5, "weakness": -1.6,
    "decline": -1.5, "declines": -1.5, "cut": -1.4, "cuts": -1.4, "warning": -2.0, "risk": -1.1,
    "risks": -1.1, "probe": -2.0, "penalty": -2.1, "fine": -1.9, "lawsuit": -2.1, "fraud": -2.8,
    "debt": -0.9, "delay": -1.3, "delays": -1.3, "slowdown": -1.7, "inflation": -1.1, "headwind": -1.4,
    "headwinds": -1.4, "outflow": -1.5, "outflows": -1.5, "crash": -2.6, "drag": -1.3, "negative": -1.5,
    "pressure": -1.2, "concern": -1.3, "concerns": -1.3, "underperform": -1.9, "volatile": -1.0,
}

NEGATORS = {"not", "no", "never", "neither", "nor", "without", "unlikely", "fails", "failed"}

EVENT_RULES = [
    ("Earnings / Results", r"\b(q[1-4]|quarter|quarterly|fy\d{2}|results?|earnings?|profit|revenue|ebitda|pat|margin)\b"),
    ("M&A / Deals", r"\b(acquir|merger|deal|order win|contract|stake|buyout|partnership|joint venture)\b"),
    ("Analyst Rating", r"\b(upgrade|downgrade|target price|brokerage|rating|buy call|sell call|outperform)\b"),
    ("Regulatory / Legal", r"\b(sebi|rbi|court|penalty|fine|notice|probe|tax|compliance|approval|usfda)\b"),
    ("Dividend / Corporate Action", r"\b(dividend|buyback|split|bonus|agm|board meeting|fundraise|qip|ipo)\b"),
    ("Macro / Policy", r"\b(inflation|cpi|gdp|repo rate|interest rate|fed|rupee|crude|tariff|budget|fii|dii)\b"),
]

ORG_KEYWORDS = [
    "RBI", "SEBI", "USFDA", "NIFTY", "SENSEX", "NSE", "BSE", "Fed", "OPEC",
    "Goldman Sachs", "Morgan Stanley", "JP Morgan", "Motilal Oswal", "Jefferies",
    "CLSA", "ICICI Securities", "HDFC Securities", "Kotak Securities",
]

COMPANY_NAMES = {c["short"]: c["name"] for c in DEFAULT_STOCK_UNIVERSE}


def _try_load_finbert():
    global _hf_pipeline, _hf_attempted
    if _hf_attempted or not USE_HF_FINBERT:
        return _hf_pipeline
    _hf_attempted = True
    try:
        from transformers import pipeline
        _hf_pipeline = pipeline("sentiment-analysis", model="ProsusAI/finbert")
    except Exception:
        _hf_pipeline = None
    return _hf_pipeline


def analyze_sentiment_text(text: str) -> Dict[str, Any]:
    """Classify financial sentiment using ProsusAI/finbert when enabled, else calibrated FinBERT-domain lexicon."""
    clean = (text or "").strip()
    if not clean:
        return {
            "label": "Neutral",
            "score": 0.0,
            "confidence": 0.5,
            "model_name": "FinBERT-Domain-Lexicon-v2",
            "market_relevance": "Insufficient text to determine sentiment direction.",
        }

    pipe = _try_load_finbert()
    if pipe is not None:
        try:
            res = pipe(clean[:512])[0]
            raw_label = str(res.get("label", "neutral")).capitalize()
            conf = float(res.get("score", 0.6))
            signed = conf if raw_label == "Positive" else (-conf if raw_label == "Negative" else 0.0)
            return {
                "label": raw_label,
                "score": round(signed, 3),
                "confidence": round(conf, 3),
                "model_name": "ProsusAI/finbert",
                "market_relevance": _relevance_note(raw_label, conf),
            }
        except Exception:
            pass

    # Calibrated domain lexicon scorer with negation window & percentage cues
    tokens = re.findall(r"[a-zA-Z%]+", clean.lower())
    total = 0.0
    hits = 0
    for i, tok in enumerate(tokens):
        val = POSITIVE_TERMS.get(tok, NEGATIVE_TERMS.get(tok, 0.0))
        if val != 0.0:
            window = tokens[max(0, i - 3):i]
            if any(w in NEGATORS for w in window):
                val = -val * 0.75
            total += val
            hits += 1

    # Numeric percentage boost cue
    if re.search(r"\b(up|rose|gained|jumped|surged|grew)\s+\d+(\.\d+)?%", clean.lower()):
        total += 1.2
        hits += 1
    if re.search(r"\b(down|fell|dropped|slumped|declined)\s+\d+(\.\d+)?%", clean.lower()):
        total -= 1.2
        hits += 1

    score = float(max(-1.0, min(1.0, total / (abs(total) + 2.5)))) if hits else 0.0
    if score >= 0.16:
        label = "Positive"
    elif score <= -0.16:
        label = "Negative"
    else:
        label = "Neutral"

    confidence = min(0.95, 0.56 + abs(score) * 0.38)
    return {
        "label": label,
        "score": round(score, 3),
        "confidence": round(confidence, 3),
        "model_name": "FinBERT-Domain-Lexicon-v2",
        "market_relevance": _relevance_note(label, confidence),
    }


def _relevance_note(label: str, confidence: float) -> str:
    if label == "Positive":
        return (
            f"Positive sentiment detected ({confidence*100:.0f}% confidence). "
            "Investors may interpret this favorably for short-to-medium term perception, though price reaction is not guaranteed."
        )
    if label == "Negative":
        return (
            f"Cautious/negative sentiment detected ({confidence*100:.0f}% confidence). "
            "This could introduce near-term volatility or downside risk; monitor upcoming disclosures and volume."
        )
    return (
        f"Neutral/mixed sentiment detected ({confidence*100:.0f}% confidence). "
        "Likely informational with limited directional shock unless paired with fresh financial catalysts."
    )


def detect_event_type(text: str) -> str:
    low = (text or "").lower()
    for name, pat in EVENT_RULES:
        if re.search(pat, low):
            return name
    return "Market Update"


def extract_entities_and_tags(text: str, symbol: str = "") -> Tuple[List[str], List[str]]:
    entities = []
    for org in ORG_KEYWORDS:
        if re.search(r"\b" + re.escape(org) + r"\b", text or "", re.IGNORECASE):
            entities.append(org)
    for c in DEFAULT_STOCK_UNIVERSE:
        short = c["short"]
        base_name = c["name"].split()[0]
        if (symbol and symbol.startswith(short)) or re.search(r"\b" + re.escape(short) + r"\b", text or "", re.IGNORECASE) or (len(base_name) > 4 and base_name.lower() in (text or "").lower()):
            if short not in entities:
                entities.append(short)

    tags = []
    event = detect_event_type(text)
    tags.append(event.lower().replace(" / ", "_").replace(" ", "_"))
    low = (text or "").lower()
    for kw in ["earnings", "dividend", "ai", "bank", "inflation", "rbi", "nifty", "growth", "valuation", "margin", "exports", "capex", "debt"]:
        if kw in low:
            tags.append(kw)
    return entities[:6], list(dict.fromkeys(tags))[:5]


def generate_ai_summary(title: str, raw_summary: str, sentiment_label: str, event_type: str) -> str:
    clean_sum = html.unescape(re.sub(r"<[^>]+>", " ", raw_summary or "")).replace("\xa0", " ").strip()
    clean_sum = re.sub(r"\s+", " ", clean_sum)
    if len(clean_sum) > 220:
        clean_sum = clean_sum[:217].rsplit(" ", 1)[0] + "..."
    if not clean_sum or clean_sum.lower() == title.lower():
        return f"[{event_type}] {title}. Classified as {sentiment_label.lower()} financial news based on headline semantics and market-impact cues."
    return f"{clean_sum} ({event_type} — {sentiment_label} tone)."


def fetch_google_news_rss(query: str, max_items: int = 8) -> List[Dict[str, Any]]:
    """Fetch real financial news headlines from Google News India RSS."""
    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-IN&gl=IN&ceid=IN:en"
    items: List[Dict[str, Any]] = []
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:max_items]:
            title = html.unescape((entry.get("title") or "").strip()).replace("\xa0", " ")
            link = (entry.get("link") or "").strip()
            if not title or not link:
                continue
            src = "Google News"
            if isinstance(entry.get("source"), dict):
                src = entry["source"].get("title", "Google News")
            elif " - " in title:
                parts = title.rsplit(" - ", 1)
                if len(parts[1]) < 40:
                    title, src = parts[0].strip(), parts[1].strip()
            summary = html.unescape(re.sub(r"<[^>]+>", " ", entry.get("summary") or "")).replace("\xa0", " ").strip()
            summary = re.sub(r"\s+", " ", summary)
            pub = datetime.utcnow()
            if getattr(entry, "published_parsed", None):
                try:
                    pub = datetime(*entry.published_parsed[:6])
                except Exception:
                    pass
            items.append({
                "title": title[:480],
                "summary": summary[:1200],
                "source": src[:110],
                "url": link[:980],
                "published_at": pub,
            })
    except Exception:
        pass
    return items
