"""LangGraph-style Stateful Tool-Calling Financial Research Agent + Qdrant RAG.
Executes real backend tools and produces grounded responses with tool-call traces and citations.
Optionally routes final narrative generation through OpenAI or Gemini when API keys are configured.
"""
import re
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import httpx
from sqlalchemy.orm import Session
from app.config import (
    DEFAULT_STOCK_UNIVERSE, SYMBOL_ALIASES, OPENAI_API_KEY, OPENAI_MODEL,
    GEMINI_API_KEY, GEMINI_MODEL,
)
from app.models import Company, NewsArticle, NewsSentiment
from app.services.market_data import normalize_symbol, ensure_company, get_prices_df, serialize_company
from app.services.fundamentals import compute_fundamental_analysis
from app.services.indicators import analyze_technicals
from app.services.sentiment_nlp import analyze_sentiment_text
from app.services.rag_store import search_documents
from app.services.screener import run_nl_screener
from app.services.ml_engine import train_and_forecast
from app.services.qa_brain import answer_open_question


def _extract_symbols(text: str, default_symbol: Optional[str] = None) -> List[str]:
    low = (text or "").lower()
    found: List[str] = []

    alias_map = {
        "reliance": "RELIANCE.NS", "ril": "RELIANCE.NS",
        "tcs": "TCS.NS", "tata consultancy": "TCS.NS",
        "infosys": "INFY.NS", "infy": "INFY.NS",
        "hdfc bank": "HDFCBANK.NS", "hdfcbank": "HDFCBANK.NS", "hdfc": "HDFCBANK.NS",
        "icici bank": "ICICIBANK.NS", "icicibank": "ICICIBANK.NS", "icici": "ICICIBANK.NS",
        "sbi": "SBIN.NS", "state bank": "SBIN.NS", "sbin": "SBIN.NS",
        "airtel": "BHARTIARTL.NS", "bharti": "BHARTIARTL.NS",
        "itc": "ITC.NS",
        "l&t": "LT.NS", "larsen": "LT.NS",
        "wipro": "WIPRO.NS",
        "hcl": "HCLTECH.NS", "hcltech": "HCLTECH.NS",
        "axis bank": "AXISBANK.NS", "axisbank": "AXISBANK.NS", "axis": "AXISBANK.NS",
        "kotak": "KOTAKBANK.NS", "kotakbank": "KOTAKBANK.NS",
        "bajaj finance": "BAJFINANCE.NS", "bajfinance": "BAJFINANCE.NS",
        "maruti": "MARUTI.NS",
        "tata motors": "TMPV.NS", "tmpv": "TMPV.NS",
        "sun pharma": "SUNPHARMA.NS", "sunpharma": "SUNPHARMA.NS",
        "hul": "HINDUNILVR.NS", "hindustan unilever": "HINDUNILVR.NS", "hindunilvr": "HINDUNILVR.NS",
        "adani": "ADANIENT.NS", "adanient": "ADANIENT.NS",
        "titan": "TITAN.NS",
        "ntpc": "NTPC.NS",
        "power grid": "POWERGRID.NS", "powergrid": "POWERGRID.NS",
        "mahindra": "M&M.NS", "m&m": "M&M.NS",
        "zomato": "ETERNAL.NS", "eternal": "ETERNAL.NS",
    }
    for kw, sym in alias_map.items():
        if re.search(r"\b" + re.escape(kw) + r"\b", low):
            if sym not in found:
                found.append(sym)
    if not found and default_symbol:
        found.append(normalize_symbol(default_symbol))
    return found


def _extract_period(text: str) -> str:
    low = (text or "").lower()
    if "5 year" in low or "5y" in low:
        return "5y"
    if "3 year" in low or "3y" in low:
        return "3y"
    if "1 year" in low or "1y" in low or "last year" in low:
        return "1y"
    if "6 month" in low or "six month" in low or "6m" in low:
        return "6m"
    if "1 month" in low or "one month" in low or "1m" in low:
        return "1m"
    if "1 week" in low or "1w" in low:
        return "1w"
    return "6m"


# ---- Registered Agent Tools ----
def tool_get_stock_price(db: Session, symbol: str) -> Dict[str, Any]:
    c = ensure_company(db, symbol)
    if not c:
        return {"error": f"Symbol {symbol} not found"}
    return {
        "symbol": c.symbol, "short": c.short_symbol, "name": c.name,
        "last_price": c.last_price, "day_change": c.day_change, "day_change_pct": c.day_change_pct,
        "week_52_high": c.week_52_high, "week_52_low": c.week_52_low, "volume": c.volume,
    }


def tool_get_historical_data(db: Session, symbol: str, period: str = "6m") -> Dict[str, Any]:
    df = get_prices_df(db, symbol, period)
    if df.empty:
        return {"error": "No history"}
    start_p = float(df.iloc[0]["close"])
    end_p = float(df.iloc[-1]["close"])
    ret_pct = (end_p - start_p) / max(start_p, 1e-6) * 100.0
    return {
        "symbol": symbol, "period": period, "bars": len(df),
        "start_date": df.iloc[0]["date"].isoformat(), "end_date": df.iloc[-1]["date"].isoformat(),
        "start_price": round(start_p, 2), "end_price": round(end_p, 2),
        "period_return_pct": round(ret_pct, 2),
        "period_high": round(float(df["high"].max()), 2),
        "period_low": round(float(df["low"].min()), 2),
    }


def tool_get_company_fundamentals(db: Session, symbol: str) -> Dict[str, Any]:
    c = ensure_company(db, symbol)
    if not c:
        return {"error": "Company not found"}
    fa = compute_fundamental_analysis(db, c)
    return {
        "symbol": c.symbol, "name": c.name, "sector": c.sector,
        "sector_score": fa["sector_score"], "global_score": fa["global_score"],
        "pe_ratio": c.pe_ratio, "pb_ratio": c.pb_ratio, "eps": c.eps,
        "roe": c.roe, "roce": c.roce, "debt_to_equity": c.debt_to_equity,
        "revenue_growth": c.revenue_growth, "net_profit_margin": c.net_profit_margin,
        "dividend_yield": c.dividend_yield, "market_cap": c.market_cap,
        "ai_explanation": fa["ai_explanation"],
    }


def tool_calculate_technical_indicators(db: Session, symbol: str) -> Dict[str, Any]:
    df = get_prices_df(db, symbol, "1y")
    tech = analyze_technicals(df)
    if "error" in tech:
        return tech
    return {
        "symbol": symbol, "overall_signal": tech["overall_signal"],
        "technical_score": tech["technical_score"],
        "rsi_14": tech["rsi_14"], "macd": tech["macd"], "macd_signal": tech["macd_signal"],
        "sma_20": tech["sma_20"], "sma_50": tech["sma_50"], "sma_200": tech["sma_200"],
        "crossover": tech["crossover"], "volatility_20d": tech["volatility_20d"],
        "support": tech["support_levels"], "resistance": tech["resistance_levels"],
    }


def tool_get_company_news(db: Session, symbol: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
    q = db.query(NewsArticle).order_by(NewsArticle.published_at.desc())
    if symbol:
        q = q.filter(NewsArticle.symbol == symbol)
    rows = q.limit(limit).all()
    if not rows and symbol:
        rows = db.query(NewsArticle).order_by(NewsArticle.published_at.desc()).limit(limit).all()
    out = []
    for a in rows:
        sent = a.sentiment
        out.append({
            "title": a.title,
            "source": a.source,
            "url": a.url,
            "published_at": a.published_at.isoformat() if a.published_at else None,
            "sentiment": sent.label if sent else "Neutral",
            "confidence": sent.confidence if sent else 0.6,
            "summary": a.ai_summary or a.summary,
        })
    return out


def tool_analyse_news_sentiment(news_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not news_items:
        return {"bias": "Neutral", "positive": 0, "neutral": 0, "negative": 0}
    pos = sum(1 for n in news_items if n["sentiment"] == "Positive")
    neg = sum(1 for n in news_items if n["sentiment"] == "Negative")
    neu = len(news_items) - pos - neg
    bias = "Bullish" if pos > neg else ("Bearish" if neg > pos else "Neutral")
    return {"bias": bias, "total": len(news_items), "positive": pos, "neutral": neu, "negative": neg}


def tool_rank_companies(db: Session, message: str) -> Optional[Dict[str, Any]]:
    """Live SQL ranking tool answering ANY highest/lowest/top/bottom/most/least query across real DB metrics."""
    low = (message or "").lower()

    has_superlative = bool(
        re.search(
            r"\b(highest|lowest|top|bottom|best|worst|most|least|largest|biggest|smallest|cheapest|"
            r"costliest|expensive|maximum|minimum|max|min|fastest|slowest|rank|ranking|leader|winner|loser|gainer)\b",
            low,
        )
    )
    if not has_superlative:
        return None

    # Metric mapping: (field, display_label, unit, default_desc, regex)
    metric_specs = [
        ("forward_pe", "Forward P/E", "x", True, r"\bforward\s*p/?e\b"),
        ("pe_ratio", "P/E Ratio", "x", True, r"\b(p/?e(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+earnings|valuation)\b"),
        ("pb_ratio", "P/B Ratio", "x", True, r"\b(p/?b(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+book)\b"),
        ("ps_ratio", "P/S Ratio", "x", True, r"\b(p/?s(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+sales)\b"),
        ("ev_to_ebitda", "EV / EBITDA", "x", True, r"\bev[\s/]*ebitda\b"),
        ("roe", "ROE", "%", True, r"\b(roe|return\s*on\s*equity)\b"),
        ("roce", "ROCE", "%", True, r"\b(roce|return\s*on\s*capital)\b"),
        ("eps", "EPS (TTM)", "₹", True, r"\b(eps|earnings\s*per\s*share)\b"),
        ("revenue_growth", "Revenue Growth", "%", True, r"\b(revenue\s*growth|sales\s*growth|fastest\s*growing)\b"),
        ("earnings_growth", "Earnings Growth", "%", True, r"\b(earnings\s*growth|profit\s*growth)\b"),
        ("net_profit_margin", "Net Profit Margin", "%", True, r"\b(net\s*(?:profit\s*)?margin|profit\s*margin|margins?)\b"),
        ("operating_margin", "Operating Margin", "%", True, r"\boperating\s*margin\b"),
        ("debt_to_equity", "Debt-to-Equity", "x", False, r"\b(debt(?:[\s-]+to[\s-]+equity)?|d/?e|leverage|borrowings?)\b"),
        ("dividend_yield", "Dividend Yield", "%", True, r"\b(dividend(?:\s*yield)?|dividends?)\b"),
        ("market_cap", "Market Cap", "₹Cr", True, r"\b(market\s*cap|market\s*capitali[sz]ation|largest\s*company|biggest\s*company|smallest\s*company)\b"),
        ("day_change_pct", "Day Change", "%", True, r"\b(gainer|loser|today|day\s*change|daily\s*return|best\s*today|worst\s*today)\b"),
        ("volume", "Trading Volume", "vol", True, r"\b(volume|most\s*traded|most\s*active)\b"),
        ("beta", "Beta (vs Market)", "", True, r"\bbeta\b"),
        ("last_price", "Share Price", "₹", True, r"\b(share\s*price|stock\s*price|price|costliest|cheapest\s*share|cheapest\s*stock)\b"),
    ]

    matched = None
    for spec in metric_specs:
        if re.search(spec[4], low):
            matched = spec
            break
    if not matched:
        return None

    field, label, unit, default_desc, _ = matched

    # Determine ascending vs descending direction
    asc_words = r"\b(lowest|least|smallest|cheapest|minimum|min|worst|bottom|slowest|loser|fewest|safest)\b"
    desc_words = r"\b(highest|most|largest|biggest|costliest|expensive|maximum|max|best|top|fastest|gainer|richest)\b"
    if re.search(asc_words, low):
        descending = False
    elif re.search(desc_words, low):
        descending = True
    else:
        descending = default_desc

    # Avoid nonsensical negative/zero P/E when asking for lowest P/E
    q = db.query(Company).filter(~Company.symbol.startswith("^"), getattr(Company, field).isnot(None))
    if field in ("pe_ratio", "forward_pe", "pb_ratio") and not descending:
        q = q.filter(getattr(Company, field) > 0)

    # Optional sector filter
    sector_filter = None
    for kw, sec in [
        ("it", "Information Technology"), ("tech", "Information Technology"), ("software", "Information Technology"),
        ("bank", "Banking & Finance"), ("banking", "Banking & Finance"), ("finance", "Banking & Finance"),
        ("pharma", "Pharma"), ("auto", "Automobiles"), ("fmcg", "FMCG"),
        ("energy", "Energy"), ("power", "Power & Utilities"), ("telecom", "Telecom"), ("infra", "Infrastructure"),
    ]:
        if re.search(r"\b" + re.escape(kw) + r"\b", low):
            sector_filter = sec
            q = q.filter(Company.sector == sec)
            break

    col = getattr(Company, field)
    rows = q.order_by(col.desc() if descending else col.asc()).limit(5).all()
    if not rows:
        return None

    def _fmt_val(v):
        if v is None:
            return "N/A"
        if unit == "₹Cr":
            cr = float(v) / 1e7
            return f"₹{cr / 1e5:.2f}L Cr" if cr >= 100000 else f"₹{cr:,.0f} Cr"
        if unit == "vol":
            return f"{float(v) / 1e5:.2f} L" if v >= 1e5 else f"{int(v):,}"
        if unit == "₹":
            return f"₹{float(v):,.2f}"
        if unit == "%":
            return f"{float(v):+.2f}%" if field == "day_change_pct" else f"{float(v):.2f}%"
        return f"{float(v):.2f}{unit}"

    top_c = rows[0]
    top_v = _fmt_val(getattr(top_c, field))
    direction_word = "Highest" if descending else "Lowest"
    scope_txt = f" in **{sector_filter}**" if sector_filter else " across your tracked NSE database"

    header = f"| Rank | Company | Sector | Price | {label} |"
    sep = "|---|---|---|---|---|"
    tbl_rows = [
        f"| **#{i}** | **{c.short_symbol}** ({c.name[:24]}) | {c.sector} | ₹{c.last_price:,.2f} | **{_fmt_val(getattr(c, field))}** |"
        for i, c in enumerate(rows, 1)
    ]

    note = ""
    if field == "pe_ratio" and top_c.short_symbol == "ETERNAL":
        note = "\n\n*Note: **ETERNAL** has an outlier P/E because it's a high-growth consumer-tech company whose current net profit is still relatively small compared to its share price.*"

    reply = (
        f"### {direction_word} {label}{scope_txt}\n\n"
        f"**#1: {top_c.name} (`{top_c.short_symbol}`)** with **{label} of {top_v}**.\n\n"
        + "\n".join([header, sep] + tbl_rows)
        + note
        + "\n\n*Source: Live cached NSE fundamentals in SQLite.*"
    )

    return {
        "reply": reply,
        "tool_trace": [{
            "tool": "rank_companies_sql",
            "args": {"metric": field, "order": "DESC" if descending else "ASC", "sector": sector_filter or "ALL"},
            "status": "completed",
            "result_summary": f"#1 {top_c.short_symbol}: {top_v}",
        }],
        "sources": [{"title": "NSE Cached Fundamentals DB", "source": "SQLite", "type": "database"}],
        "symbol": top_c.symbol,
        "widgets": {},
        "engine": "StockSense SQL Ranking Tool",
        "table": {
            "title": f"{direction_word} {label}{' — ' + sector_filter if sector_filter else ' (NSE Universe)'}",
            "columns": ["Rank", "Company", "Sector", "Price (₹)", label],
            "rows": [
                [f"#{i}", f"{c.short_symbol} ({c.name[:22]})", c.sector, f"₹{c.last_price:,.2f}", _fmt_val(getattr(c, field))]
                for i, c in enumerate(rows, 1)
            ],
        },
    }


def tool_compare_companies(db: Session, symbols: List[str], period: str = "1y") -> Dict[str, Any]:
    items = []
    for sym in symbols[:3]:
        c = ensure_company(db, sym)
        if not c:
            continue
        hist = tool_get_historical_data(db, c.symbol, period)
        items.append({
            "symbol": c.short_symbol, "name": c.name, "sector": c.sector,
            "last_price": c.last_price, "pe_ratio": c.pe_ratio, "pb_ratio": c.pb_ratio,
            "roe": c.roe, "roce": c.roce, "debt_to_equity": c.debt_to_equity,
            "revenue_growth": c.revenue_growth, "net_profit_margin": c.net_profit_margin,
            "period_return_pct": hist.get("period_return_pct"),
        })
    return {"period": period, "companies": items}


# ---- Concept Knowledge Base for educational financial questions ----
CONCEPT_ANSWERS = {
    "rsi": (
        "**RSI (Relative Strength Index)** measures the speed and magnitude of recent price changes on a 0–100 scale (typically over 14 sessions).\n\n"
        "- **RSI < 30 (Oversold):** Selling pressure may be stretched; watch for potential mean-reversion or stabilization.\n"
        "- **RSI 30–40:** Bearish/weakening momentum, though near oversold support zones. For example, an RSI of **35** signals subdued demand and cautious sentiment, not an automatic buy signal.\n"
        "- **RSI 40–60:** Neutral/balanced trading range.\n"
        "- **RSI > 70 (Overbought):** Strong upward stretch; watch for consolidation or pullback risk.\n\n"
        "Always confirm RSI signals with moving averages, volume, support levels, and fundamental quality."
    ),
    "pe_pb": (
        "**P/E Ratio vs. P/B Ratio — Key Differences**\n\n"
        "| Aspect | P/E Ratio (Price-to-Earnings) | P/B Ratio (Price-to-Book) |\n"
        "|---|---|---|\n"
        "| **Formula** | Share Price ÷ EPS | Share Price ÷ Book Value per Share |\n"
        "| **Measures** | How much investors pay per ₹1 of earnings | Market price relative to net asset value |\n"
        "| **Best For** | Profitable IT, FMCG, Pharma, Consumer firms | Banks, NBFCs, Capital-heavy/asset-rich firms |\n"
        "| **Caution** | Distorted during cyclical profit troughs | Less informative for asset-light tech firms |\n\n"
        "Comparing both ratios against **sector peers** and ROE gives far stronger valuation context than viewing them in isolation."
    ),
}


def _try_llm_synthesis(question: str, context_json: str) -> Optional[str]:
    prompt = (
        "You are StockSense AI, an institutional Indian equity research assistant. "
        "Answer ONLY using the verified JSON tool outputs and RAG sources below. "
        "Be concise, structured in clean Markdown, cite exact numbers, and add a brief non-advice disclaimer.\n\n"
        f"User Question: {question}\n\nVerified Tool Context:\n{context_json[:7000]}"
    )
    if OPENAI_API_KEY:
        try:
            with httpx.Client(timeout=20.0) as client:
                r = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    json={"model": OPENAI_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.25},
                )
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
    if GEMINI_API_KEY:
        try:
            with httpx.Client(timeout=20.0) as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
                r = client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                if r.status_code == 200:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass
    return None


def run_financial_agent(db: Session, message: str, active_symbol: Optional[str] = None) -> Dict[str, Any]:
    """Orchestrate multi-tool LangGraph-style reasoning pipeline."""
    low = (message or "").lower()
    symbols = _extract_symbols(message, active_symbol)
    period = _extract_period(message)

    tool_trace: List[Dict[str, Any]] = []
    sources: List[Dict[str, str]] = []
    context: Dict[str, Any] = {}
    widgets: Dict[str, Any] = {}

# ---- Rich Beginner-Friendly Financial Concepts & Meta Q&A ----
CONCEPT_QA = [
    (
        ("difference between p/e and p/b", "pe vs pb", "p/e vs p/b"),
        "**P/E Ratio vs. P/B Ratio — Key Differences**\n\n"
        "| Aspect | P/E Ratio (Price-to-Earnings) | P/B Ratio (Price-to-Book) |\n"
        "|---|---|---|\n"
        "| **Formula** | Share Price ÷ EPS | Share Price ÷ Book Value per Share |\n"
        "| **Measures** | How much investors pay per ₹1 of profit | Market price relative to net assets |\n"
        "| **Best For** | IT, FMCG, Pharma, Consumer firms | Banks, NBFCs, asset-heavy industries |\n"
        "| **Caution** | Distorted during profit dips | Less useful for asset-light tech firms |\n\n"
        "Always compare both ratios against **sector peers** and ROE rather than in isolation.",
        "StockSense AI Financial Glossary",
    ),
    (
        ("what is a stock", "what are stocks", "what is a share", "how does the stock market work", "how do stocks work"),
        "A **stock (or share)** is a tiny ownership slice of a real company — like owning a small piece of Reliance, TCS, or HDFC Bank.\n\n"
        "- When a company earns more profit and grows over time, more investors want a slice, so the share price usually **goes up**.\n"
        "- Some companies also share extra cash with owners each year as **dividends**.\n"
        "- In India, shares are bought and sold on exchanges like **NSE** and **BSE**.",
        "Beginner Investing Guide",
    ),
    (
        ("what is nifty", "what is sensex", "what is bank nifty", "nifty 50"),
        "- **NIFTY 50** is the combined scoreboard of **50 of India's biggest NSE companies** — when NIFTY goes up, the broader Indian market had a strong day.\n"
        "- **SENSEX** tracks **30 major companies** on the BSE.\n"
        "- **BANK NIFTY** tracks major **Indian banks** (HDFC Bank, ICICI Bank, SBI, Kotak, Axis, etc.).",
        "Indian Market Basics",
    ),
    (
        ("what is p/e", "what is pe ratio", "price to earnings"),
        "**P/E Ratio (Price-to-Earnings)** tells you *how many years of current annual profit* you are paying to buy a stock.\n\n"
        "- **Low P/E (e.g. 12–18x):** Cheaper relative to profit (could be a bargain, or slow growth).\n"
        "- **High P/E (e.g. 40x+):** Expensive relative to profit — investors expect strong future growth.\n"
        "- **Rule of thumb:** Always compare a company's P/E to other companies in the **same sector**.",
        "Fundamental Analysis Guide",
    ),
    (
        ("what is roe", "what is roce", "return on equity"),
        "- **ROE (Return on Equity):** Out of every ₹100 of shareholders' money, how much net profit the company generates per year. Above **15%** is generally strong (e.g., TCS averages ~45%).\n"
        "- **ROCE (Return on Capital Employed):** Same idea, but also includes borrowed money (debt), so it measures how efficiently management uses *all* capital.",
        "Fundamental Analysis Guide",
    ),
    (
        ("what is eps", "earnings per share"),
        "**EPS (Earnings Per Share)** is the company's total net profit divided by the total number of shares.\n\nThink of it as **how many rupees of profit belong to each single share** you own. Steady EPS growth over several years is a strong business sign.",
        "Fundamental Analysis Guide",
    ),
    (
        ("debt to equity", "what is d/e", "leverage"),
        "**Debt-to-Equity (D/E)** compares what a company **owes** (loans) vs what it **owns** (shareholders' equity).\n\n"
        "- **Below 0.5x:** Conservative, low debt (generally safer).\n"
        "- **Above 1.5x:** Heavy borrowing — risky if interest rates rise or sales slow down.\n"
        "*(Note: Banks naturally have higher ratios because lending is their core business.)*",
        "Fundamental Analysis Guide",
    ),
    (
        ("what is market cap", "market capitalization"),
        "**Market Cap (Market Capitalization)** is the total price tag to buy the *entire* company: `Share Price × Total Shares`.\n\n"
        "- **Large-cap** (e.g. RELIANCE, TCS, HDFCBANK): Established giants, generally calmer.\n"
        "- **Mid-cap / Small-cap:** Smaller companies with higher growth potential *and* higher swings.",
        "Beginner Investing Guide",
    ),
    (
        ("what is dividend", "dividend yield"),
        "A **dividend** is a slice of a company's profit paid back to shareholders in cash.\n\n"
        "**Dividend Yield (%)** = `(Annual Dividend ÷ Share Price) × 100`. A 3% yield means roughly ₹3 cash per year for every ₹100 invested.",
        "Beginner Investing Guide",
    ),
    (
        ("what is macd", "moving average", "what is sma", "what is ema", "golden cross", "death cross"),
        "- **SMA / EMA (Moving Averages):** Smooth out daily zig-zags to reveal the true trend (20D = short-term, 50D = medium-term, 200D = long-term).\n"
        "- **Golden Cross:** 50-day SMA climbs *above* 200-day SMA → long-term upbeat trend.\n"
        "- **Death Cross:** 50-day SMA drops *below* 200-day SMA → cautious trend.\n"
        "- **MACD:** Measures the gap between fast (12D) and slow (26D) EMAs to spot momentum shifts.",
        "Technical Analysis Guide",
    ),
    (
        ("bull vs bear", "what is bullish", "what is bearish"),
        "- **Bullish** = Expecting prices to **rise** (like a bull thrusting its horns upward).\n"
        "- **Bearish** = Expecting prices to **fall** (like a bear swiping its paws downward).\n"
        "- **Neutral** = Expecting sideways movement or waiting for clearer evidence.",
        "Market Basics",
    ),
    (
        ("what is beta", "what is sharpe", "what is drawdown", "what is volatility"),
        "- **Volatility:** How wildly a stock jumps up and down. Higher = bumpier ride.\n"
        "- **Beta (β):** Sensitivity vs NIFTY 50 (`1.0` = moves with market, `1.5` = 50% wilder, `0.7` = calmer).\n"
        "- **Max Drawdown:** The worst temporary peak-to-bottom drop over a period.\n"
        "- **Sharpe Ratio:** Measures how much extra return you earned for the bumpiness endured (above `1.0` is strong).",
        "Portfolio Risk Guide",
    ),
    (
        ("why do stock", "why do share prices", "up and down", "how to start investing", "gambling"),
        "Stock prices move constantly based on **supply and demand** driven by:\n"
        "- **Company profits & growth:** Better earnings attract buyers.\n"
        "- **News & future expectations:** Investors buy based on where they think the business is heading.\n"
        "- **Macro factors:** RBI interest rates, inflation, global markets, and foreign investor (FII) flows.\n\n"
        "Long-term investing focuses on owning strong businesses at reasonable prices — unlike short-term speculation, it's backed by real company earnings and assets.",
        "Beginner Investing Guide",
    ),
]


def _try_general_llm(question: str) -> Optional[str]:
    prompt = (
        "You are StockSense AI, a friendly, clear, accurate Indian stock market research assistant. "
        "Answer the user's question naturally, concisely, and accurately in plain English (good for beginners!). "
        "If it's a casual question about you, answer honestly as an AI built for StockSense AI. "
        "Never pretend to be human and never give SEBI investment advice.\n\n"
        f"User: {question}"
    )
    if OPENAI_API_KEY:
        try:
            with httpx.Client(timeout=18.0) as client:
                r = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    json={"model": OPENAI_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
                )
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
    if GEMINI_API_KEY:
        try:
            with httpx.Client(timeout=18.0) as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
                r = client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                if r.status_code == 200:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass
    return None


def run_financial_agent(db: Session, message: str, active_symbol: Optional[str] = None) -> Dict[str, Any]:
    """Orchestrate multi-tool LangGraph-style reasoning pipeline."""
    low = (message or "").lower().strip()
    explicit_symbols = _extract_symbols(message, None)
    symbols = explicit_symbols if explicit_symbols else ([normalize_symbol(active_symbol)] if active_symbol else [])
    period = _extract_period(message)

    tool_trace: List[Dict[str, Any]] = []
    sources: List[Dict[str, str]] = []
    context: Dict[str, Any] = {}
    widgets: Dict[str, Any] = {}

    # 0. Questions addressed to the assistant ("are you human?", "do you only work on stocks?", "what can you do?", "can you predict accurately?")
    is_meta_question = bool(
        re.search(
            r"\b(are you|do you|can you|will you|could you|how do you|who are you|what are you|who made you|who built you|"
            r"your name|only work|work on .* only|stock related questions only|what can you do|how can you help|"
            r"hello|hi+|hey+|good (morning|afternoon|evening)|thanks?|thank you|thx|bye|help me)\b",
            low,
        )
    )
    if is_meta_question and not explicit_symbols and not any(k in low for k in ("compare my portfolio", "my watchlist", "unusual trading volume", "generate a detailed report")):
        llm_ans = _try_general_llm(message)
        if llm_ans:
            return {
                "reply": llm_ans,
                "tool_trace": [{"tool": "llm_chat", "args": {"intent": "conversational"}, "status": "completed", "result_summary": "Natural LLM reply"}],
                "sources": [],
                "symbol": active_symbol,
                "widgets": {},
                "engine": "LLM Assistant",
            }
        if "only" in low or "related questions" in low or "work on" in low or "scope" in low:
            reply = (
                "Mostly **yes** — I'm built specifically to be your **Indian stock market & financial research assistant**, so I'm at my best with NSE stocks, ratios, news, portfolios, PDF filings, ML forecasts, and beginner investing questions!\n\n"
                "I can also chat politely about how I work and explain any financial concept in plain English. *(And if you want full ChatGPT-style open-ended conversation on every topic, you can add an optional `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env` — my codebase is already wired for it!)*"
            )
        elif any(k in low for k in ("accurate", "guarantee", "sure", "100%", "always right")):
            reply = (
                "Great question — **no AI or ML model can predict the stock market with 100% accuracy**, because unexpected news, global events, and earnings surprises move prices instantly.\n\n"
                "That's why our **ML Forecast** page benchmarks every model honestly against a **Naive Baseline** and shows an **80% prediction range** instead of promising one exact number."
            )
        elif any(k in low for k in ("human", "real", "bot", "robot", "person", "who are you", "what are you", "your name")):
            reply = (
                "No — I'm **StockSense AI**, an AI-powered stock market research assistant (not a human!). "
                "I connect directly to your NSE market database, technical indicators, FinBERT-style news analyzer, Qdrant document vault, ML forecasting engine, and personal portfolio."
            )
        elif any(k in low for k in ("thank", "thx")):
            reply = "You're very welcome! Ask me anytime if you want to explore a company, learn a financial concept, check your portfolio, or upload a report."
        elif any(k in low for k in ("bye", "goodbye", "see you")):
            reply = "Goodbye! Feel free to come back anytime — your watchlist, portfolio, briefings, and uploaded documents are saved safely."
        else:
            reply = (
                "Hi! I'm **StockSense AI** — here's what I can do for you right now:\n"
                "- **Analyze any NSE company** (e.g. *\"Analyse TCS over the last 6 months\"*)\n"
                "- **Compare companies** (e.g. *\"Compare TCS and Infosys\"*)\n"
                "- **Explain any stock term** (e.g. *\"What is P/E ratio?\"* or *\"What does RSI 35 mean?\"*)\n"
                "- **Check your portfolio & watchlist** (e.g. *\"Compare my portfolio with NIFTY 50\"*)\n"
                "- **Read your uploaded PDFs** (upload any annual/quarterly report in the left vault!)"
            )
        return {
            "reply": reply,
            "tool_trace": [{"tool": "intent_router", "args": {"intent": "conversational"}, "status": "completed", "result_summary": "Answered naturally"}],
            "sources": [],
            "symbol": active_symbol,
            "widgets": {},
            "engine": "StockSense AI Assistant",
        }

    # 0.5 Live SQL Ranking Tool ("which company has highest P/E ratio?", "lowest debt bank", "top dividend stocks", etc.)
    if db is not None and not explicit_symbols:
        ranked = tool_rank_companies(db, message)
        if ranked:
            return ranked

    # 1. Check educational concept queries (before single-company report!)
    if "rsi of" in low or ("what does" in low and "rsi" in low) or ("what is rsi" in low):
        num_match = re.search(r"rsi\s*(?:of\s*)?(\d+)", low)
        rsi_val = int(num_match.group(1)) if num_match else 35
        tool_trace.append({"tool": "knowledge_base_lookup", "args": {"topic": f"RSI {rsi_val}"}, "status": "completed"})
        extra = ""
        if rsi_val < 30:
            extra = f"\n\nFor your specific value (**RSI {rsi_val}**): the stock is in **oversold** territory."
        elif rsi_val <= 40:
            extra = f"\n\nFor your specific value (**RSI {rsi_val}**): the stock shows **weak/cautious momentum approaching oversold**."
        elif rsi_val >= 70:
            extra = f"\n\nFor your specific value (**RSI {rsi_val}**): the stock is in **overbought** territory."
        return {
            "reply": CONCEPT_ANSWERS["rsi"] + (extra if num_match else ""),
            "tool_trace": tool_trace,
            "sources": [{"title": "Technical Analysis Guide (Wilder RSI)", "type": "concept"}],
            "symbol": active_symbol,
            "widgets": {},
            "engine": "StockSense Agent + RAG",
        }

    for triggers, answer, src_title in CONCEPT_QA:
        if any(t in low for t in triggers):
            return {
                "reply": answer,
                "tool_trace": [{"tool": "knowledge_base_lookup", "args": {"topic": src_title}, "status": "completed", "result_summary": "Plain-English explanation"}],
                "sources": [{"title": src_title, "type": "concept"}],
                "symbol": active_symbol,
                "widgets": {},
                "engine": "StockSense AI Glossary",
            }

    # Explicit check: only run a full 7-tool company research brief if the user named a stock OR explicitly referred to analyzing the active stock!
    explicit_company_intent = bool(explicit_symbols) or bool(
        re.search(r"\b(this stock|this company|current stock|active stock|analyse|analyze|health|healthy|fundamental|technical|forecast|predict|target|outlook|performance|perform|risks? of|valuation|quarterly results?|overview|price)\b", low)
    )
    is_special_flow = any(k in low for k in ("find companies", "screen", "stocks with", "filter companies", "compare", " vs ", "versus", "news", "sentiment", "it companies"))
    if not explicit_company_intent and not is_special_flow:
        llm_ans = _try_general_llm(message)
        if llm_ans:
            return {
                "reply": llm_ans,
                "tool_trace": [{"tool": "llm_chat", "args": {"intent": "general_qa"}, "status": "completed", "result_summary": "Natural LLM reply"}],
                "sources": [],
                "symbol": active_symbol,
                "widgets": {},
                "engine": "LLM Assistant",
            }
        # Flexible semantic QA Brain + live Qdrant RAG (handles ANY wording, slang, typo, project or finance question!)
        return answer_open_question(message, active_symbol=active_symbol)

    # 2. Check screener queries
    if any(k in low for k in ["find companies", "screen", "stocks with", "filter companies"]):
        res = run_nl_screener(db, message)
        tool_trace.append({"tool": "screen_stocks", "args": {"query": message}, "status": "completed", "result_summary": f"{res['match_count']} matches"})
        lines = [f"**Natural Language Screener Result** — {res['explanation']}\n"]
        if res["parsed_filters"]:
            lines.append("**Applied Filters:** " + ", ".join(f"`{f['label']} {f['op']} {f['value']}`" for f in res["parsed_filters"]) + "\n")
        for s in res["results"][:8]:
            lines.append(f"- **{s['short_symbol']}** ({s['sector']}): ₹{s.get('last_price') or 'N/A'} | P/E: {s.get('pe_ratio') or 'N/A'} | ROE: {s.get('roe') or 'N/A'}% | Rev Growth: {s.get('revenue_growth') or 'N/A'}% | D/E: {s.get('debt_to_equity') or 'N/A'}")
        return {
            "reply": "\n".join(lines),
            "tool_trace": tool_trace,
            "sources": [{"title": "NSE Cached Fundamentals Universe", "type": "database"}],
            "symbol": active_symbol,
            "widgets": {"screener_matches": res["results"][:6]},
            "engine": "StockSense Agent",
        }

    # 3. Comparison intent
    if ("compare" in low or " vs " in low or "versus" in low) and len(symbols) >= 2:
        comp = tool_compare_companies(db, symbols[:3], period)
        tool_trace.append({"tool": "compare_companies", "args": {"symbols": symbols[:3], "period": period}, "status": "completed"})
        context["comparison"] = comp
        rag_hits = search_documents(message, limit=3)
        tool_trace.append({"tool": "retrieve_financial_docs", "args": {"query": message, "top_k": 3}, "status": "completed", "result_summary": f"{len(rag_hits)} chunks"})
        for h in rag_hits:
            sources.append({"title": h["title"], "source": h["source"], "type": "qdrant_rag"})

        llm = _try_llm_synthesis(message, json.dumps(context))
        if llm:
            return {"reply": llm, "tool_trace": tool_trace, "sources": sources, "symbol": symbols[0], "widgets": {}, "engine": "LLM + Tool Agent"}

        cs = comp["companies"]
        header = "| Metric | " + " | ".join(c["symbol"] for c in cs) + " |"
        sep = "|---|" + "|".join("---" for _ in cs) + "|"
        rows = [
            ("Price (₹)", [f"₹{c['last_price']:,.2f}" if c["last_price"] else "N/A" for c in cs]),
            (f"{period.upper()} Return", [f"{c['period_return_pct']:+.1f}%" if c["period_return_pct"] is not None else "N/A" for c in cs]),
            ("P/E Ratio", [f"{c['pe_ratio']:.1f}x" if c["pe_ratio"] else "N/A" for c in cs]),
            ("P/B Ratio", [f"{c['pb_ratio']:.1f}x" if c["pb_ratio"] else "N/A" for c in cs]),
            ("ROE", [f"{c['roe']:.1f}%" if c["roe"] else "N/A" for c in cs]),
            ("ROCE", [f"{c['roce']:.1f}%" if c["roce"] else "N/A" for c in cs]),
            ("Rev Growth", [f"{c['revenue_growth']:+.1f}%" if c["revenue_growth"] is not None else "N/A" for c in cs]),
            ("Net Margin", [f"{c['net_profit_margin']:.1f}%" if c["net_profit_margin"] is not None else "N/A" for c in cs]),
            ("Debt / Equity", [f"{c['debt_to_equity']:.2f}x" if c["debt_to_equity"] is not None else "N/A" for c in cs]),
        ]
        table = "\n".join([header, sep] + [f"| **{lbl}** | " + " | ".join(vals) + " |" for lbl, vals in rows])
        best_roe = max((c for c in cs if c["roe"] is not None), key=lambda x: x["roe"], default=None)
        best_ret = max((c for c in cs if c["period_return_pct"] is not None), key=lambda x: x["period_return_pct"], default=None)
        low_pe = min((c for c in cs if c["pe_ratio"] is not None and c["pe_ratio"] > 0), key=lambda x: x["pe_ratio"], default=None)
        insights = []
        if best_roe:
            insights.append(f"**Profitability Leader:** {best_roe['symbol']} leads with ROE of {best_roe['roe']:.1f}%.")
        if best_ret:
            insights.append(f"**Price Momentum ({period.upper()}):** {best_ret['symbol']} outperformed with {best_ret['period_return_pct']:+.1f}%.")
        if low_pe:
            insights.append(f"**Valuation:** {low_pe['symbol']} trades at the lower trailing P/E multiple ({low_pe['pe_ratio']:.1f}x).")
        reply = (
            f"### Head-to-Head Comparison: {' vs '.join(c['symbol'] for c in cs)}\n\n"
            f"{table}\n\n"
            "**Key Takeaways**\n" + "\n".join(f"- {x}" for x in insights)
            + "\n\n*For educational research only — not investment advice.*"
        )
        return {"reply": reply, "tool_trace": tool_trace, "sources": sources or [{"title": "NSE Fundamentals DB", "type": "database"}], "symbol": symbols[0], "widgets": {}, "engine": "StockSense Agent"}

    # 4. General News query without specific stock
    if not symbols and ("news" in low or "market" in low or "sentiment" in low or "it companies" in low):
        news = tool_get_company_news(db, None, limit=6)
        sent = tool_analyse_news_sentiment(news)
        tool_trace.append({"tool": "get_company_news", "args": {"scope": "MARKET", "limit": 6}, "status": "completed"})
        tool_trace.append({"tool": "analyse_news_sentiment", "args": {"articles": len(news)}, "status": "completed"})
        lines = [f"### Market News & Sentiment Digest — Overall Bias: **{sent['bias']}** ({sent['positive']} Positive / {sent['neutral']} Neutral / {sent['negative']} Negative)\n"]
        for n in news:
            lines.append(f"- **[{n['sentiment']}]** {n['title']} *({n['source']})*")
            sources.append({"title": n["title"], "source": n["source"], "url": n["url"], "type": "news"})
        lines.append("\n*Always verify original filings and articles before acting.*")
        return {"reply": "\n".join(lines), "tool_trace": tool_trace, "sources": sources, "symbol": active_symbol, "widgets": {}, "engine": "StockSense Agent"}

    # 5. Full single-company AI Research Agent workflow
    sym = symbols[0] if symbols else "RELIANCE.NS"
    price = tool_get_stock_price(db, sym)
    tool_trace.append({"tool": "get_stock_price", "args": {"symbol": sym}, "status": "completed", "result_summary": f"₹{price.get('last_price')}"})
    hist = tool_get_historical_data(db, sym, period)
    tool_trace.append({"tool": "get_historical_data", "args": {"symbol": sym, "period": period}, "status": "completed", "result_summary": f"{hist.get('period_return_pct')}%"})
    fund = tool_get_company_fundamentals(db, sym)
    tool_trace.append({"tool": "get_company_fundamentals", "args": {"symbol": sym}, "status": "completed", "result_summary": f"Score {fund.get('sector_score')}/100"})
    tech = tool_calculate_technical_indicators(db, sym)
    tool_trace.append({"tool": "calculate_technical_indicators", "args": {"symbol": sym}, "status": "completed", "result_summary": f"{tech.get('overall_signal')} | RSI {tech.get('rsi_14')}"})
    news = tool_get_company_news(db, sym, limit=4)
    sent = tool_analyse_news_sentiment(news)
    tool_trace.append({"tool": "get_company_news", "args": {"symbol": sym}, "status": "completed", "result_summary": f"{len(news)} articles"})
    tool_trace.append({"tool": "analyse_news_sentiment", "args": {"articles": len(news)}, "status": "completed", "result_summary": sent["bias"]})
    rag_hits = search_documents(message, symbol=sym, limit=3)
    tool_trace.append({"tool": "retrieve_financial_docs", "args": {"symbol": sym, "query": message[:60]}, "status": "completed", "result_summary": f"{len(rag_hits)} RAG chunks"})

    # Optional ML snippet if user asks about forecast/prediction
    ml_summary = None
    if any(k in low for k in ["predict", "forecast", "target", "future", "ml", "outlook"]):
        df = get_prices_df(db, sym, "2y")
        ml = train_and_forecast(sym, df, horizon_days=5)
        if "error" not in ml:
            ml_summary = ml
            tool_trace.append({"tool": "ml_forecast_engine", "args": {"symbol": sym, "horizon": 5}, "status": "completed", "result_summary": f"{ml['direction']} ₹{ml['ensemble_predicted_price']}"})

    for n in news:
        sources.append({"title": n["title"], "source": n["source"], "url": n["url"], "type": "news"})
    for h in rag_hits:
        sources.append({"title": f"{h['title']} ({h['period']})", "source": h["source"], "type": "qdrant_rag"})

    context = {"price": price, "history": hist, "fundamentals": fund, "technicals": tech, "sentiment": sent, "news": news, "rag_context": rag_hits}
    if ml_summary:
        context["ml_forecast"] = {
            "direction": ml_summary["direction"],
            "predicted": ml_summary["ensemble_predicted_price"],
            "interval": ml_summary["prediction_interval"],
            "best_model": ml_summary["best_model"],
        }

    llm = _try_llm_synthesis(message, json.dumps(context))
    if llm:
        return {
            "reply": llm, "tool_trace": tool_trace, "sources": sources, "symbol": sym,
            "widgets": {"rsi": tech.get("rsi_14"), "volatility": tech.get("volatility_20d"), "volume": price.get("volume"), "score": fund.get("sector_score")},
            "engine": "LLM + LangGraph Tool Agent",
        }

    # Structured grounded synthesis
    parts = [
        f"### {fund.get('name', sym)} (`{price.get('short')}`) — AI Research Brief\n",
        f"**Price & Momentum:** Trading at **₹{price.get('last_price', 0):,.2f}** ({price.get('day_change_pct', 0):+.2f}% today). "
        f"Over the past **{period.upper()}**, the stock returned **{hist.get('period_return_pct', 0):+.1f}%** "
        f"(range ₹{hist.get('period_low', 0):,.2f} – ₹{hist.get('period_high', 0):,.2f}).",
        f"\n**Fundamental Health ({fund.get('sector_score')}/100 vs {fund.get('sector')} peers):**\n"
        f"- Valuation: P/E **{_fmt(fund.get('pe_ratio'), 'x')}** | P/B **{_fmt(fund.get('pb_ratio'), 'x')}** | EPS **{_fmt(fund.get('eps'), '', '₹')}**\n"
        f"- Quality: ROE **{_fmt(fund.get('roe'), '%')}** | ROCE **{_fmt(fund.get('roce'), '%')}** | Net Margin **{_fmt(fund.get('net_profit_margin'), '%')}**\n"
        f"- Growth & Leverage: Rev Growth **{_fmt(fund.get('revenue_growth'), '%')}** | D/E **{_fmt(fund.get('debt_to_equity'), 'x')}**",
        f"\n**Technical Signals ({tech.get('overall_signal')} — Score {tech.get('technical_score')}/100):**\n"
        f"- RSI(14): **{tech.get('rsi_14')}** | MACD: **{tech.get('macd')}** | 20D Volatility: **{tech.get('volatility_20d')}%**\n"
        f"- Trend Regime: **{tech.get('crossover')}**\n"
        f"- Key Support: ₹{tech['support_levels'][0]:,.2f} | Resistance: ₹{tech['resistance_levels'][0]:,.2f}" if tech.get("support_levels") else "",
        f"\n**News Sentiment ({sent['bias']}):** {sent['positive']} Positive, {sent['neutral']} Neutral, {sent['negative']} Negative across {sent['total']} tracked articles."
        + (f"\n- Latest: *{news[0]['title']}* ({news[0]['source']})" if news else ""),
    ]
    if ml_summary:
        parts.append(
            f"\n**Illustrative 5-Day ML Forecast ({ml_summary['best_model']}):** "
            f"**{ml_summary['direction']}** scenario around **₹{ml_summary['ensemble_predicted_price']:,.2f}** "
            f"(80% interval: ₹{ml_summary['prediction_interval']['low']:,.2f} – ₹{ml_summary['prediction_interval']['high']:,.2f})."
        )
    if rag_hits:
        parts.append(f"\n**Retrieved Knowledge Context:** {rag_hits[0]['text'][:240]}...")

    parts.append("\n*Grounded strictly in cached NSE market data & Qdrant RAG documents. Educational research only — not investment advice.*")

    return {
        "reply": "\n".join(p for p in parts if p),
        "tool_trace": tool_trace,
        "sources": sources,
        "symbol": sym,
        "widgets": {
            "rsi": tech.get("rsi_14"),
            "volatility": tech.get("volatility_20d"),
            "volume": price.get("volume"),
            "score": fund.get("sector_score"),
            "signal": tech.get("overall_signal"),
        },
        "engine": "StockSense Tool Agent + Qdrant RAG",
    }


def _fmt(val, suffix="", prefix=""):
    if val is None:
        return "N/A"
    return f"{prefix}{val:.2f}{suffix}"
