"""AI Stock Research Copilot — App-Aware Tool Orchestrator & Document Intelligence (Personalized RAG).
Understands the entire StockSense AI application:
  1. Strong fundamental stock screening (e.g. "Find five fundamentally strong IT companies.")
  2. Portfolio vs NIFTY 50 benchmarking (e.g. "Compare my portfolio with NIFTY 50.")
  3. Watchlist unusual volume/anomaly scanner (e.g. "Which stocks in my watchlist have unusual trading volume?")
  4. Recent stock decline forensic explainer (e.g. "Explain why this stock has fallen recently.")
  5. Batch PDF research report generator (e.g. "Generate a detailed report on my selected companies.")
  6. Personalized Document Intelligence Q&A over user-uploaded PDFs/TXT/CSV/MD financial filings!
"""
import io
import re
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.models import (
    User, Company, Watchlist, Portfolio, NewsArticle, UploadedDocument, ResearchReport,
)
from app.services.market_data import normalize_symbol, ensure_company, get_prices_df, serialize_company
from app.services.indicators import analyze_technicals
from app.services.anomaly import detect_anomalies
from app.services.portfolio_risk import compute_portfolio_analytics
from app.services.pdf_report import build_research_report
from app.services.rag_store import search_documents
from app.services.ai_agent import _extract_symbols, run_financial_agent


def extract_text_from_upload(filename: str, raw_bytes: bytes) -> str:
    low = filename.lower()
    if low.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = []
        for idx, page in enumerate(reader.pages[:40]):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"[Page {idx+1}] {txt}")
        return "\n\n".join(pages)
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return raw_bytes.decode(enc)
        except Exception:
            continue
    return ""


def _extract_metric_rows_from_text(text: str) -> List[List[str]]:
    """Extract structured (Financial Metric | Value | Source Sentence) triples from financial documents."""
    metric_patterns = [
        ("Revenue", r"\b(total\s+revenue|revenue|sales|turnover)\b"),
        ("Net Profit / PAT", r"\b(net\s+profit|net\s+income|profit\s+after\s+tax|pat)\b"),
        ("Operating Profit / EBITDA", r"\b(ebitda|operating\s+profit|operating\s+income|ebit)\b"),
        ("Margin", r"\b(gross\s+margin|operating\s+margin|net\s+margin|ebitda\s+margin|margins?)\b"),
        ("EPS", r"\b(eps|earnings\s+per\s+share)\b"),
        ("Free Cash Flow / CFO", r"\b(free\s+cash\s+flow|cash\s+flow\s+from\s+operations|operating\s+cash\s+flow)\b"),
        ("Dividend / Buyback", r"\b(dividend|buyback|shareholder\s+returns?)\b"),
        ("Guidance / Outlook", r"\b(guidance|outlook|expected\s+to|forecast)\b"),
        ("Debt / Capex", r"\b(debt|capex|capital\s+expenditure|borrowings?)\b"),
    ]
    val_re = re.compile(r"(₹\s?[\d,]+(?:\.\d+)?\s*(?:cr|crore|crores|lakh|billion|million|bn|m)?|\$\s?[\d,]+(?:\.\d+)?\s*(?:billion|million|bn|m)?|\d+(?:\.\d+)?\s*%|\d+(?:\.\d+)?\s*(?:crore|crores|cr|billion|million|bn))", re.IGNORECASE)

    sentences = re.split(r"(?<=[.!?])\s+|\n+", re.sub(r"\s+", " ", text or ""))
    rows: List[List[str]] = []
    seen_metrics = set()
    for sent in sentences:
        s = sent.strip()
        if len(s) < 18:
            continue
        m_val = val_re.search(s)
        if not m_val:
            continue
        for label, pat in metric_patterns:
            if label in seen_metrics:
                continue
            if re.search(pat, s, re.IGNORECASE):
                rows.append([label, m_val.group(0).strip(), s[:190] + ("…" if len(s) > 190 else "")])
                seen_metrics.add(label)
                break
        if len(rows) >= 9:
            break
    return rows


def run_copilot(
    db: Session,
    message: str,
    user: Optional[User] = None,
    active_symbol: Optional[str] = "RELIANCE.NS",
    selected_symbols: Optional[List[str]] = None,
    doc_id: Optional[int] = None,
) -> Dict[str, Any]:
    q = (message or "").strip()
    low = q.lower()
    reasoning_steps: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []
    actions: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []
    focus_sym = normalize_symbol(active_symbol or "RELIANCE.NS")
    extracted_syms = _extract_symbols(q, None)

    def _step(tool: str, detail: str, ms: int = 12):
        reasoning_steps.append({"tool": tool, "detail": detail, "duration_ms": ms})

    # ---- Intent A: Uploaded Document Intelligence (Personalized RAG) ----
    if doc_id is not None:
        t0 = time.time()
        doc_q = db.query(UploadedDocument).filter(UploadedDocument.id == doc_id)
        doc = doc_q.first()
        if not doc:
            return {
                "reply": "The selected document could not be found. Please upload or pick another report.",
                "reasoning_steps": [{"tool": "load_document", "detail": "Document missing", "duration_ms": 2}],
                "tables": [], "actions": [], "citations": [], "symbol": focus_sym,
            }
        # Strict ownership gate
        if doc.user_id is not None and (not user or doc.user_id != user.id):
            return {
                "reply": "Access denied: this uploaded document belongs to a different user account.",
                "reasoning_steps": [{"tool": "auth_ownership_check", "detail": "Denied cross-user access", "duration_ms": 2}],
                "tables": [], "actions": [], "citations": [], "symbol": focus_sym,
            }
        hits = search_documents(
            q,
            limit=5,
            user_id=user.id if (user and doc.user_id is not None) else None,
            doc_id=doc.id,
        )
        _step(
            "query_uploaded_document",
            f"Retrieved {len(hits)} semantic chunk(s) from \"{doc.title}\" ({doc.doc_type}, {doc.period})",
            int((time.time() - t0) * 1000) + 8,
        )
        combined_text = "\n ".join(h["text"] for h in hits) if hits else (doc.text_content or "")[:3500]
        metric_rows = _extract_metric_rows_from_text(combined_text)
        if not metric_rows and doc.text_content:
            metric_rows = _extract_metric_rows_from_text(doc.text_content[:6000])
        _step("extract_financial_metrics", f"Extracted {len(metric_rows)} metric-value-evidence row(s)", 14)

        for h in hits:
            citations.append({"title": doc.title, "period": doc.period, "score": h["score"], "excerpt": h["text"][:240]})

        if metric_rows:
            tables.append({
                "title": f"Extracted Metrics — {doc.title}",
                "columns": ["Financial Metric", "Value", "Exact Sentence from Document"],
                "rows": metric_rows,
            })

        # Keyword-focused guidance snippet
        guidance_lines = [
            s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", combined_text))
            if any(k in s.lower() for k in ("guidance", "outlook", "expect", "risk", "margin", "revenue", "growth", "profit"))
        ][:3]
        reply = f"Analyzed **{doc.title}** (`{doc.filename}`, {doc.period})."
        if metric_rows:
            reply += f" Extracted **{len(metric_rows)} key financial metric(s)** with verbatim supporting sentences in the table below."
        if guidance_lines:
            reply += "\n\n**Key Highlights & Guidance from Document:**\n" + "\n".join(f"- {g[:230]}" for g in guidance_lines)
        elif hits:
            reply += f"\n\n**Most Relevant Passage:**\n> {hits[0]['text'][:320]}"

        return {
            "reply": reply,
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": actions,
            "citations": citations,
            "symbol": doc.symbol or focus_sym,
            "intent": "document_qa",
        }

    # ---- Intent B: Compare My Portfolio with NIFTY 50 ----
    if "portfolio" in low and ("nifty" in low or "benchmark" in low or "compare" in low or "market" in low):
        if not user:
            return {
                "reply": "Please **log in** first so Copilot can access your private portfolio and benchmark it against **NIFTY 50**.",
                "reasoning_steps": [{"tool": "auth_check", "detail": "User not signed in", "duration_ms": 2}],
                "tables": [], "actions": [{"label": "Log in", "route": "/login"}], "citations": [], "symbol": "^NSEI",
            }
        t0 = time.time()
        pf = db.query(Portfolio).filter(Portfolio.user_id == user.id).first()
        pf_data = compute_portfolio_analytics(db, pf) if pf else None
        nifty_df = get_prices_df(db, "^NSEI", "1y")
        _step("get_user_portfolio", f"Loaded {len(pf_data['holdings']) if pf_data else 0} holdings for {user.email}", int((time.time() - t0) * 1000) + 6)
        _step("fetch_nifty_benchmark", f"Loaded {len(nifty_df)} daily bars for NIFTY 50 (^NSEI)", 10)

        if not pf_data or not pf_data["holdings"]:
            return {
                "reply": "Your portfolio currently has no equity holdings. Use **Quick Paper Trade** on `/dashboard` or add holdings on `/portfolio`, then ask again!",
                "reasoning_steps": reasoning_steps,
                "tables": [], "actions": [{"label": "Open My Hub", "route": "/dashboard"}], "citations": [], "symbol": "^NSEI",
            }

        # Calculate 1Y/6M/1M returns for NIFTY 50 & portfolio curve
        def _ret(series, n):
            if len(series) < 2:
                return 0.0
            sub = series[-n:] if len(series) >= n else series
            return round((float(sub[-1]) / max(float(sub[0]), 1e-6) - 1.0) * 100.0, 2)

        pf_vals = [x["value"] for x in pf_data.get("performance_series", [])]
        n_vals = nifty_df["close"].tolist() if not nifty_df.empty else []
        n_ret_1m, n_ret_3m, n_ret_6m = _ret(n_vals, 22), _ret(n_vals, 66), _ret(n_vals, 130)
        p_ret_1m, p_ret_3m, p_ret_6m = _ret(pf_vals, 22), _ret(pf_vals, 66), _ret(pf_vals, 130)
        n_vol = round(float(pd.Series(n_vals).pct_change().dropna().std() * np.sqrt(252) * 100.0), 2) if len(n_vals) > 20 else 14.0
        rm = pf_data["risk_metrics"]
        alpha_6m = round(p_ret_6m - n_ret_6m, 2)
        _step("compute_benchmark_metrics", f"Computed 1M/3M/6M returns, Beta ({rm['beta']}), Sharpe ({rm['sharpe_ratio']}) & Alpha ({alpha_6m:+.2f}%)", 15)

        tables.append({
            "title": "Your Portfolio vs NIFTY 50 Benchmark",
            "columns": ["Metric", "Your Portfolio", "NIFTY 50", "Difference"],
            "rows": [
                ["1M Return", f"{p_ret_1m:+.2f}%", f"{n_ret_1m:+.2f}%", f"{p_ret_1m - n_ret_1m:+.2f}%"],
                ["3M Return", f"{p_ret_3m:+.2f}%", f"{n_ret_3m:+.2f}%", f"{p_ret_3m - n_ret_3m:+.2f}%"],
                ["6M / Curve Return", f"{p_ret_6m:+.2f}%", f"{n_ret_6m:+.2f}%", f"{alpha_6m:+.2f}%"],
                ["Annualized Volatility", f"{rm['volatility_pct']:.2f}%", f"{n_vol:.2f}%", f"{rm['volatility_pct'] - n_vol:+.2f}%"],
                ["Beta vs NIFTY 50", f"{rm['beta']:.2f}", "1.00", f"{rm['beta'] - 1.0:+.2f}"],
                ["Max Drawdown", f"{rm['max_drawdown_pct']:.2f}%", "—", rm["risk_level"]],
                ["Sharpe Ratio", f"{rm['sharpe_ratio']:.2f}", "—", "vs 6.5% Rf"],
            ],
        })
        verdict = "outperformed" if alpha_6m >= 0 else "lagged"
        reply = (
            f"### Portfolio vs NIFTY 50 Comparison\n"
            f"Your portfolio (value **₹{pf_data['current_value']:,.2f}**, unrealized **{pf_data['unrealized_pnl_pct']:+.2f}%**) "
            f"has **{verdict}** NIFTY 50 by **{alpha_6m:+.2f}%** over the tracked curve window, "
            f"with Beta **{rm['beta']:.2f}** and annualized volatility **{rm['volatility_pct']:.1f}%** (vs NIFTY {n_vol:.1f}%)."
        )
        return {
            "reply": reply,
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": [{"label": "Open Full Portfolio & Risk", "route": "/portfolio"}],
            "citations": [{"title": "Your Portfolio Holdings", "period": "Live DB", "score": 1.0, "excerpt": f"{len(pf_data['holdings'])} active NSE holdings"}],
            "symbol": "^NSEI",
            "intent": "portfolio_vs_nifty",
        }

    # ---- Intent C: Which stocks in my watchlist have unusual trading volume? ----
    if "watchlist" in low and ("unusual" in low or "volume" in low or "spike" in low or "anomaly" in low):
        if not user:
            return {
                "reply": "Please **log in** so Copilot can scan your personalized watchlist for unusual trading volume spikes.",
                "reasoning_steps": [{"tool": "auth_check", "detail": "User not signed in", "duration_ms": 2}],
                "tables": [], "actions": [{"label": "Log in", "route": "/login"}], "citations": [], "symbol": focus_sym,
            }
        t0 = time.time()
        wl = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
        _step("get_user_watchlist", f"Fetched {len(wl)} watched ticker(s) for {user.email}", 6)

        rows = []
        flagged = []
        for w in wl:
            df = get_prices_df(db, w.symbol, "1y")
            if len(df) < 40:
                continue
            an = detect_anomalies(df, lookback=120)
            avg_vol = float(df["volume"].tail(20).mean() or 1.0)
            last_vol = float(df.iloc[-1]["volume"] or 0.0)
            ratio = round(last_vol / max(avg_vol, 1.0), 2)
            latest_ev = an["events"][0] if an["events"] else None
            status = "Spike / Alert" if (ratio >= 1.5 or an["latest_alert"]) else "Normal"
            if status != "Normal" or ratio >= 1.2:
                flagged.append(w.symbol.replace(".NS", ""))
            rows.append([
                w.symbol.replace(".NS", ""),
                f"{ratio:.2f}x",
                str(an["anomaly_count"]),
                latest_ev["date"] if latest_ev else "—",
                latest_ev["reason"][:68] if latest_ev else "Trading within normal band",
            ])
        rows.sort(key=lambda r: float(r[1].replace("x", "")), reverse=True)
        _step("scan_watchlist_anomalies", f"Ran Isolation Forest + Z-score volume scan across {len(rows)} stocks", int((time.time() - t0) * 1000) + 18)

        tables.append({
            "title": "Watchlist Unusual Trading Volume Scan (Isolation Forest)",
            "columns": ["Stock", "Vol / 20D Avg", "120D Anomalies", "Last Spike", "Signal Detail"],
            "rows": rows,
        })
        reply = (
            f"Scanned **{len(rows)}** stock(s) in your watchlist using **Isolation Forest & Z-score volume ratios**.\n"
            + (
                f"Notable volume/activity leaders: **{', '.join(flagged[:4])}**."
                if flagged
                else "No extreme abnormal volume spike occurred in the latest session — table shows historical anomalies ranked by volume ratio."
            )
        )
        return {
            "reply": reply,
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": [{"label": "Open Full Anomaly Detector", "route": "/analysis"}],
            "citations": [{"title": "Isolation Forest Scanner", "period": "120 Trading Days", "score": 1.0, "excerpt": f"Scanned {len(rows)} symbols"}],
            "symbol": focus_sym,
            "intent": "watchlist_anomalies",
        }

    # ---- Intent C2: Live SQL Metric Ranking ("highest P/E", "lowest debt", "biggest market cap", etc.) ----
    if any(k in low for k in ("highest", "lowest", "largest", "biggest", "smallest", "cheapest", "costliest", "most expensive", "least debt", "gainer", "loser")) and any(
        k in low for k in ("p/e", "pe", "p/b", "pb", "roe", "roce", "eps", "debt", "margin", "dividend", "market cap", "growth", "volume", "beta", "price", "gainer", "loser", "ratio", "ration")
    ):
        from app.services.ai_agent import tool_rank_companies
        ranked = tool_rank_companies(db, q)
        if ranked:
            t = ranked.pop("table", None)
            return {
                "reply": ranked["reply"].split("\n\n|")[0],
                "reasoning_steps": [
                    {"tool": s["tool"], "detail": s.get("result_summary") or "Completed", "duration_ms": 8}
                    for s in ranked.get("tool_trace", [])
                ],
                "tables": [t] if t else [],
                "actions": [
                    {"label": f"Analyze {ranked['symbol'].replace('.NS', '')}", "route": "/analysis"},
                    {"label": f"Debate {ranked['symbol'].replace('.NS', '')}", "route": "/debate"},
                ],
                "citations": [{"title": "NSE Cached Fundamentals DB", "period": "Live SQLite", "score": 1.0, "excerpt": "Sorted live across tracked NSE companies"}],
                "symbol": ranked["symbol"],
                "intent": "sql_ranking",
            }

    # ---- Intent D: Find N fundamentally strong [sector] companies ----
    if any(k in low for k in ("find", "strong", "top", "best", "screen")) and any(k in low for k in ("it", "tech", "bank", "pharma", "auto", "fmcg", "energy", "fundamental", "companies", "stocks")):
        t0 = time.time()
        num_match = re.search(r"\b(five|three|four|six|\d+)\b", low)
        word_map = {"three": 3, "four": 4, "five": 5, "six": 6}
        if num_match:
            tok = num_match.group(1)
            limit = word_map[tok] if tok in word_map else int(tok)
        else:
            limit = 5
        limit = max(2, min(10, limit))

        sector_filter = None
        for kw, sec in [
            ("it ", "Information Technology"), ("it.", "Information Technology"), ("tech", "Information Technology"),
            ("software", "Information Technology"), ("bank", "Banking & Finance"), ("finance", "Banking & Finance"),
            ("pharma", "Pharma"), ("auto", "Automobiles"), ("fmcg", "FMCG"), ("energy", "Energy"),
        ]:
            if kw in low + " ":
                sector_filter = sec
                break

        cq = db.query(Company).filter(~Company.symbol.startswith("^"), Company.last_price.isnot(None))
        if sector_filter:
            cq = cq.filter(Company.sector == sector_filter)
        comps = cq.all()

        def _quality_score(c: Company) -> float:
            s = 0.0
            if c.roe is not None:
                s += min(35.0, max(0.0, c.roe * 0.9))
            if c.revenue_growth is not None:
                s += min(25.0, max(-5.0, c.revenue_growth * 1.4))
            if c.net_profit_margin is not None:
                s += min(25.0, max(0.0, c.net_profit_margin * 1.0))
            if c.debt_to_equity is not None:
                s += max(0.0, 15.0 - c.debt_to_equity * 10.0)
            return round(s, 1)

        ranked = sorted(comps, key=_quality_score, reverse=True)[:limit]
        _step(
            "screen_fundamental_stocks",
            f"Scored {len(comps)} {sector_filter or 'NSE'} companies on ROE, Rev Growth, Margin & Low Debt",
            int((time.time() - t0) * 1000) + 10,
        )

        tables.append({
            "title": f"Top {len(ranked)} Fundamentally Strong {sector_filter or 'NSE'} Companies",
            "columns": ["Rank", "Company", "Price (₹)", "P/E", "ROE %", "Rev Gr %", "D/E", "Quality Score"],
            "rows": [
                [
                    f"#{i}",
                    f"{c.short_symbol} ({c.name[:22]})",
                    f"₹{c.last_price:,.2f}",
                    f"{c.pe_ratio:.1f}x" if c.pe_ratio else "N/A",
                    f"{c.roe:.1f}%" if c.roe is not None else "N/A",
                    f"{c.revenue_growth:+.1f}%" if c.revenue_growth is not None else "N/A",
                    f"{c.debt_to_equity:.2f}x" if c.debt_to_equity is not None else "N/A",
                    f"{_quality_score(c):.1f}/100",
                ]
                for i, c in enumerate(ranked, 1)
            ],
        })
        names = ", ".join(f"**{c.short_symbol}**" for c in ranked)
        note = ""
        if sector_filter and len(ranked) < limit:
            note = f" *(Note: {len(ranked)} {sector_filter} stocks are currently cached in your local NSE universe.)*"
        reply = (
            f"Here are the **{len(ranked)} strongest {sector_filter or 'NSE'} companies** ranked by composite quality "
            f"(ROE, YoY revenue growth, net profit margin & conservative leverage): {names}.{note}"
        )
        return {
            "reply": reply,
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": [
                {"label": "Open Screener", "route": "/screener"},
                {"label": f"Debate {ranked[0].short_symbol}" if ranked else "Debate", "route": "/debate"},
            ],
            "citations": [{"title": "NSE Fundamentals Universe", "period": "Latest Cached", "score": 1.0, "excerpt": f"Ranked {len(comps)} companies"}],
            "symbol": ranked[0].symbol if ranked else focus_sym,
            "intent": "screen_strong_stocks",
        }

    # ---- Intent E: Explain why this stock has fallen recently ----
    if any(k in low for k in ("fallen", "fall", "dropped", "drop", "down", "declined", "decline", "why is", "crash", "lost")):
        sym = extracted_syms[0] if extracted_syms else focus_sym
        c = ensure_company(db, sym)
        df = get_prices_df(db, c.symbol, "1y")
        tech = analyze_technicals(df)
        an = detect_anomalies(df, lookback=90)
        news_rows = db.query(NewsArticle).filter(NewsArticle.symbol == c.symbol).order_by(NewsArticle.published_at.desc()).limit(6).all()
        neg_news = [n for n in news_rows if n.sentiment and n.sentiment.label == "Negative"]

        def _period_chg(n):
            if len(df) < 2:
                return 0.0
            s = df["close"].tail(n).values
            return round((float(s[-1]) / max(float(s[0]), 1e-6) - 1.0) * 100.0, 2)

        r1m, r3m, r6m = _period_chg(22), _period_chg(66), _period_chg(130)
        peak = float(df["high"].tail(180).max()) if not df.empty else (c.last_price or 0)
        dd_from_peak = round(((c.last_price or 0) - peak) / max(peak, 1e-6) * 100.0, 2)

        _step("fetch_price_drawdown", f"Measured {c.short_symbol} drawdown from 180D peak: {dd_from_peak:+.1f}%", 10)
        _step("calculate_technicals", f"RSI(14)={tech.get('rsi_14')}, Regime={tech.get('overall_signal')}, {tech.get('crossover')}", 12)
        _step("scan_news_and_anomalies", f"Found {len(neg_news)} negative headline(s) and {an['anomaly_count']} anomaly day(s)", 14)

        tables.append({
            "title": f"Recent Drawdown Diagnostics — {c.short_symbol}",
            "columns": ["Driver / Metric", "Current Reading", "Implication"],
            "rows": [
                ["1M / 3M / 6M Return", f"{r1m:+.1f}% / {r3m:+.1f}% / {r6m:+.1f}%", "Momentum trajectory"],
                ["Drawdown from 180D High", f"{dd_from_peak:+.1f}% (Peak ₹{peak:,.0f})", "Overhead supply zone"],
                ["RSI (14)", f"{tech.get('rsi_14')}", "Oversold (<35) / Weak (<45)" if (tech.get("rsi_14") or 50) < 45 else "Balanced"],
                ["Trend Regime", tech.get("crossover", "—"), tech.get("overall_signal", "Neutral")],
                ["Trailing P/E & D/E", f"{c.pe_ratio or 'N/A'}x | {c.debt_to_equity or 'N/A'}x", "Valuation & leverage context"],
                ["Negative News Count", f"{len(neg_news)} / {len(news_rows)}", neg_news[0].title[:65] if neg_news else "No major negative headline cached"],
            ],
        })
        reply = (
            f"### Why {c.name} (`{c.short_symbol}`) Has Moved Lower\n"
            f"- **Price Action:** Currently at **₹{c.last_price:,.2f}**, **{dd_from_peak:+.1f}%** below its 180-day peak of ₹{peak:,.0f} (1M: **{r1m:+.1f}%**, 3M: **{r3m:+.1f}%**, 6M: **{r6m:+.1f}%**).\n"
            f"- **Technical Pressure:** Signal is **{tech.get('overall_signal')}** with RSI(14) at **{tech.get('rsi_14')}** and *{tech.get('crossover')}*.\n"
            f"- **News & Volatility:** 20D volatility sits at **{tech.get('volatility_20d')}%** with **{len(neg_news)}** cautious headline(s) and **{an['anomaly_count']}** anomalous trading session(s) in the last 90 days."
        )
        return {
            "reply": reply,
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": [
                {"label": "Bull vs Bear Debate", "route": "/debate"},
                {"label": "Full Technicals", "route": "/analysis"},
            ],
            "citations": [{"title": n.title, "period": "News", "score": 0.9, "excerpt": n.source} for n in news_rows[:3]],
            "symbol": c.symbol,
            "intent": "explain_decline",
        }

    # ---- Intent F: Generate detailed PDF report(s) on selected companies ----
    if "generate" in low and "report" in low:
        targets = extracted_syms or (selected_symbols[:2] if selected_symbols else [focus_sym])
        targets = list(dict.fromkeys(normalize_symbol(s) for s in targets))[:3]
        gen_rows = []
        for sym in targets:
            c = ensure_company(db, sym)
            if not c:
                continue
            t0 = time.time()
            rep = build_research_report(db, c, include_ml=False)
            if user and rep.get("id"):
                rec = db.query(ResearchReport).filter(ResearchReport.id == rep["id"]).first()
                if rec:
                    rec.user_id = user.id
                    db.commit()
            _step("generate_research_report", f"Built institutional PDF report for {c.short_symbol}", int((time.time() - t0) * 1000) + 5)
            gen_rows.append([c.short_symbol, rep["fundamental_analysis"]["sector_score"], rep["technical_analysis"]["overall_signal"], "Ready (PDF)"])
            actions.append({"label": f"Download {c.short_symbol} PDF", "href": rep["pdf_url"]})

        tables.append({
            "title": "Generated Institutional Research Reports",
            "columns": ["Company", "Sector Score", "Technical Signal", "Status"],
            "rows": gen_rows,
        })
        return {
            "reply": f"Generated **{len(gen_rows)}** downloadable PDF research report(s) with embedded charts, fundamentals, technicals, risks & peer comparisons.",
            "reasoning_steps": reasoning_steps,
            "tables": tables,
            "actions": actions,
            "citations": [],
            "symbol": targets[0],
            "intent": "generate_reports",
        }

    # ---- Default Fallback: Delegate to existing multi-tool AI Financial Agent ----
    res = run_financial_agent(db, q, active_symbol=focus_sym)
    return {
        "reply": res.get("reply", ""),
        "reasoning_steps": [
            {"tool": t.get("tool", "tool"), "detail": t.get("result_summary") or "Completed", "duration_ms": 14}
            for t in res.get("tool_trace", [])
        ],
        "tables": [],
        "actions": [{"label": "Open Debate Room", "route": "/debate"}],
        "citations": [{"title": s.get("title", ""), "period": s.get("type", "source"), "score": 0.9, "excerpt": s.get("source", "")} for s in res.get("sources", [])[:4]],
        "symbol": res.get("symbol") or focus_sym,
        "intent": "general_agent",
    }
