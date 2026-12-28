"""Institutional AI Equity Research Report Generator (JSON + Printable ReportLab PDF with Matplotlib Charts).
Styled after Module 8 Reference (Image 9): crisp blue institutional header, side-by-side price/volume/relative return charts,
structured analysis sections, data sources, timestamps, and disclaimer.
"""
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable, PageBreak
from sqlalchemy.orm import Session
from app.config import REPORTS_DIR
from app.models import Company, NewsArticle, ResearchReport
from app.services.market_data import get_prices_df
from app.services.fundamentals import compute_fundamental_analysis
from app.services.indicators import analyze_technicals
from app.services.ml_engine import train_and_forecast


def _plot_price_chart(df: pd.DataFrame, title: str) -> bytes:
    fig, ax = plt.subplots(figsize=(5.0, 2.3), dpi=160)
    dates = pd.to_datetime(df["date"])
    ax.plot(dates, df["close"], color="#1d6fa5", linewidth=1.6)
    ax.fill_between(dates, df["close"], df["close"].min() * 0.98, color="#1d6fa5", alpha=0.08)
    ax.set_title(title, fontsize=9, fontweight="bold", color="#0f172a", loc="left")
    ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8")
    ax.tick_params(labelsize=7, colors="#475569")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def _plot_volume_chart(df: pd.DataFrame, title: str) -> bytes:
    fig, ax = plt.subplots(figsize=(5.0, 2.3), dpi=160)
    dates = pd.to_datetime(df["date"])
    vol_m = df["volume"].astype(float) / 1e6
    ax.bar(dates, vol_m, color="#4f9da6", alpha=0.75, width=1.6)
    ax.set_title(title + " (M shares)", fontsize=9, fontweight="bold", color="#0f172a", loc="left")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax.tick_params(labelsize=7, colors="#475569")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def _plot_relative_chart(stock_df: pd.DataFrame, bench_df: pd.DataFrame, label: str) -> bytes:
    fig, ax = plt.subplots(figsize=(5.0, 2.3), dpi=160)
    s = stock_df.set_index("date")["close"]
    b = bench_df.set_index("date")["close"]
    aligned = pd.concat([s.rename("s"), b.rename("b")], axis=1).dropna()
    if len(aligned) > 5:
        s_ret = (aligned["s"] / aligned["s"].iloc[0] - 1.0) * 100.0
        b_ret = (aligned["b"] / aligned["b"].iloc[0] - 1.0) * 100.0
        dates = pd.to_datetime(aligned.index)
        ax.plot(dates, s_ret, color="#1d6fa5", linewidth=1.6, label=label)
        ax.plot(dates, b_ret, color="#94a3b8", linewidth=1.2, linestyle="--", label="NIFTY 50")
        ax.axhline(0, color="#cbd5e1", linewidth=0.8)
        ax.legend(fontsize=7, frameon=False)
    ax.set_title("Relative Performance vs NIFTY 50 (%)", fontsize=9, fontweight="bold", color="#0f172a", loc="left")
    ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8")
    ax.tick_params(labelsize=7, colors="#475569")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def build_research_report(db: Session, company: Company, include_ml: bool = True) -> Dict[str, Any]:
    df = get_prices_df(db, company.symbol, "1y")
    df_2y = get_prices_df(db, company.symbol, "2y")
    nifty_df = get_prices_df(db, "^NSEI", "1y")

    fundamentals = compute_fundamental_analysis(db, company)
    technicals = analyze_technicals(df_2y if len(df_2y) > len(df) else df)

    news_rows = (
        db.query(NewsArticle)
        .filter(NewsArticle.symbol == company.symbol)
        .order_by(NewsArticle.published_at.desc())
        .limit(6)
        .all()
    )
    news_items = [{
        "title": n.title,
        "source": n.source,
        "url": n.url,
        "published_at": n.published_at.isoformat() if n.published_at else None,
        "sentiment": n.sentiment.label if n.sentiment else "Neutral",
        "summary": n.ai_summary or n.summary,
    } for n in news_rows]

    # Relative returns vs NIFTY 50
    stock_1y_ret = 0.0
    nifty_1y_ret = 0.0
    if len(df) > 2:
        stock_1y_ret = round((float(df.iloc[-1]["close"]) / float(df.iloc[0]["close"]) - 1.0) * 100.0, 2)
    if len(nifty_df) > 2:
        nifty_1y_ret = round((float(nifty_df.iloc[-1]["close"]) / float(nifty_df.iloc[0]["close"]) - 1.0) * 100.0, 2)
    div_y = round(company.dividend_yield or 0.0, 2)

    # Peer comparison
    peers = (
        db.query(Company)
        .filter(Company.sector == company.sector, ~Company.symbol.startswith("^"))
        .limit(5)
        .all()
    )
    peer_table = [{
        "symbol": p.short_symbol,
        "name": p.name,
        "last_price": p.last_price,
        "pe_ratio": p.pe_ratio,
        "roe": p.roe,
        "revenue_growth": p.revenue_growth,
        "debt_to_equity": p.debt_to_equity,
    } for p in peers]

    ml_forecast = None
    if include_ml and len(df_2y) >= 120:
        ml_res = train_and_forecast(company.symbol, df_2y, horizon_days=5)
        if "error" not in ml_res:
            ml_forecast = {
                "horizon_days": ml_res["horizon_days"],
                "current_price": ml_res["current_price"],
                "predicted_price": ml_res["ensemble_predicted_price"],
                "return_pct": ml_res["ensemble_return_pct"],
                "direction": ml_res["direction"],
                "interval": ml_res["prediction_interval"],
                "best_model": ml_res["best_model"],
                "leaderboard": ml_res["leaderboard"][:5],
            }

    # Risk analysis bullets
    risks = []
    if company.pe_ratio and company.pe_ratio > 40:
        risks.append(f"Valuation Risk: Trailing P/E of {company.pe_ratio:.1f}x implies elevated market expectations; earnings disappointments may trigger multiple compression.")
    if company.debt_to_equity and company.debt_to_equity > 1.0:
        risks.append(f"Leverage Risk: Debt-to-Equity ratio of {company.debt_to_equity:.2f}x raises sensitivity to interest rate shifts.")
    vol20 = technicals.get("volatility_20d")
    if vol20 and vol20 > 28:
        risks.append(f"Market Volatility Risk: 20-day annualized volatility ({vol20:.1f}%) is elevated relative to typical large-cap equities.")
    neg_news = sum(1 for n in news_items if n["sentiment"] == "Negative")
    if neg_news >= 2:
        risks.append(f"Sentiment Risk: {neg_news} recent news items carry negative sentiment flags.")
    if not risks:
        risks.append("Broad macroeconomic risks including RBI policy shifts, currency fluctuations, raw-material costs, and global equity flows apply.")

    pos_n = sum(1 for n in news_items if n["sentiment"] == "Positive")
    neg_n = sum(1 for n in news_items if n["sentiment"] == "Negative")
    overall_sent = "Bullish" if pos_n > neg_n else ("Bearish" if neg_n > pos_n else "Neutral")

    now_iso = datetime.utcnow().isoformat()
    report_data = {
        "title": f"{company.short_symbol}:NSE ({company.name}) — AI Research Report",
        "symbol": company.symbol,
        "short_symbol": company.short_symbol,
        "company_name": company.name,
        "sector": company.sector,
        "industry": company.industry,
        "generated_at": now_iso,
        "data_source": "Yahoo Finance (yfinance) + StockSense AI Analytics Engine",
        "last_price": company.last_price,
        "market_cap": company.market_cap,
        "company_overview": company.description or f"{company.name} operates in the {company.industry} segment within India's {company.sector} sector, listed on the NSE.",
        "relative_returns": [
            {"security": f"{company.short_symbol} ({company.name})", "capital_gain": stock_1y_ret, "dividend_return": div_y, "total_return": round(stock_1y_ret + div_y, 2)},
            {"security": "NIFTY 50 Benchmark", "capital_gain": nifty_1y_ret, "dividend_return": 1.3, "total_return": round(nifty_1y_ret + 1.3, 2)},
        ],
        "financial_performance": {
            "annual": fundamentals["annual_financials"][-4:],
            "quarterly_analysis": fundamentals["quarterly_analysis"],
        },
        "fundamental_analysis": {
            "sector_score": fundamentals["sector_score"],
            "global_score": fundamentals["global_score"],
            "health_label": fundamentals["health_label"],
            "ai_explanation": fundamentals["ai_explanation"],
            "key_ratios": fundamentals["factor_breakdown"][:12],
        },
        "technical_analysis": {
            "overall_signal": technicals.get("overall_signal", "Neutral"),
            "technical_score": technicals.get("technical_score", 50),
            "rsi_14": technicals.get("rsi_14"),
            "macd": technicals.get("macd"),
            "sma_20": technicals.get("sma_20"),
            "sma_50": technicals.get("sma_50"),
            "sma_200": technicals.get("sma_200"),
            "crossover": technicals.get("crossover"),
            "volatility_20d": technicals.get("volatility_20d"),
            "support_levels": technicals.get("support_levels", []),
            "resistance_levels": technicals.get("resistance_levels", []),
            "signals": technicals.get("signals", []),
        },
        "news_analysis": {
            "overall_sentiment": overall_sent,
            "positive": pos_n,
            "negative": neg_n,
            "articles": news_items,
        },
        "risk_analysis": risks,
        "peer_comparison": peer_table,
        "ml_forecast": ml_forecast,
        "conclusion": (
            f"Based on StockSense AI's multi-factor evaluation, {company.name} achieves a fundamental sector score of "
            f"{fundamentals['sector_score']}/100 ({fundamentals['health_label']}), a technical regime reading of "
            f"{technicals.get('overall_signal', 'Neutral')} (RSI {technicals.get('rsi_14', 'N/A')}), and {overall_sent.lower()} "
            f"recent news sentiment. Investors should weigh its {company.pe_ratio or 'N/A'}x valuation and risk factors "
            f"against their personal horizon and asset allocation before making investment decisions."
        ),
        "price_series": [
            {"date": r["date"].isoformat(), "close": round(float(r["close"]), 2), "volume": int(r["volume"])}
            for _, r in df.tail(180).iterrows()
        ],
        "disclaimer": (
            "Any information in this report is provided for educational and informational research only and should not "
            "be regarded as investment advice or a recommendation to buy, sell, or hold any security. "
            "Consult a SEBI-registered investment advisor before making financial decisions."
        ),
    }

    # Generate PDF file
    pdf_filename = f"StockSense_Report_{company.short_symbol}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
    pdf_path = REPORTS_DIR / pdf_filename
    _render_pdf(report_data, df, nifty_df, pdf_path)

    rec = ResearchReport(
        symbol=company.symbol,
        title=report_data["title"],
        content_json=json.dumps(report_data),
        pdf_path=str(pdf_path),
        data_source=report_data["data_source"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    report_data["id"] = rec.id
    report_data["pdf_url"] = f"/api/reports/{rec.id}/pdf"
    return report_data


def _render_pdf(data: Dict[str, Any], df: pd.DataFrame, nifty_df: pd.DataFrame, out_path: Path):
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=32, rightMargin=32, topMargin=28, bottomMargin=32,
        title=data["title"],
    )
    styles = getSampleStyleSheet()
    blue = colors.HexColor("#1d6fa5")
    dark = colors.HexColor("#0f172a")
    slate = colors.HexColor("#475569")
    light_bg = colors.HexColor("#f1f5f9")

    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=11, textColor=blue, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=dark)
    small = ParagraphStyle("Small", parent=styles["Normal"], fontSize=7, leading=9.5, textColor=slate)

    elems = []

    # Institutional blue header banner (Image 9 style)
    banner_tbl = Table(
        [[
            Paragraph(f"<font color='white' size='14'><b>{data['short_symbol']}:NSE ({data['company_name']})</b></font><br/><font color='#dbeafe' size='8'>{data['sector']}  |  {data['industry']}  |  CMP: ₹{data['last_price'] or 'N/A'}</font>", body),
            Paragraph(f"<font color='#dbeafe' size='7.5'>StockSense AI Research</font><br/><font color='white' size='10'><b>Detailed Stock Report</b></font><br/><font color='#dbeafe' size='7'>{data['generated_at'][:10]}</font>", ParagraphStyle("R", parent=body, alignment=2)),
        ]],
        colWidths=[370, 160],
    )
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), blue),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    elems.append(banner_tbl)
    elems.append(Spacer(1, 10))

    # Row 1 Charts: Adjusted Closing & Share Volume
    if len(df) > 10:
        p_img = Image(io.BytesIO(_plot_price_chart(df.tail(252), "Closing Price (1Y, ₹)")), width=258, height=120)
        v_img = Image(io.BytesIO(_plot_volume_chart(df.tail(252), "Share Volume")), width=258, height=120)
        c_tbl = Table([[p_img, v_img]], colWidths=[265, 265])
        c_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        elems.append(c_tbl)
        elems.append(Spacer(1, 8))

        # Relative Returns Table + Relative Performance Chart
        ret_rows = [["Security", "Capital Gain", "Div. Yield", "Total Return"]]
        for r in data["relative_returns"]:
            ret_rows.append([r["security"][:28], f"{r['capital_gain']:+.1f}%", f"{r['dividend_return']:.1f}%", f"{r['total_return']:+.1f}%"])
        ret_tbl = Table(ret_rows, colWidths=[122, 46, 42, 48])
        ret_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), light_bg),
            ("TEXTCOLOR", (0, 0), (-1, 0), dark),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        rel_img = Image(io.BytesIO(_plot_relative_chart(df.tail(252), nifty_df.tail(252) if len(nifty_df) > 5 else df.tail(252), data["short_symbol"])), width=258, height=118)
        rr_wrap = Table([[ret_tbl, rel_img]], colWidths=[265, 265])
        rr_wrap.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        elems.append(rr_wrap)

    # Company Overview
    elems.append(Paragraph("Company Overview", h2))
    elems.append(Paragraph(data["company_overview"][:1100], body))

    # Fundamental Analysis
    fa = data["fundamental_analysis"]
    elems.append(Paragraph(f"Fundamental Analysis (Sector Score: {fa['sector_score']}/100 — {fa['health_label']})", h2))
    elems.append(Paragraph(fa["ai_explanation"], body))
    elems.append(Spacer(1, 5))
    ratio_rows = [["Metric", data["short_symbol"], "Sector Avg", "Universe Avg", "Factor Score"]]
    for r in fa["key_ratios"][:10]:
        v = f"{r['value']}{r['unit']}" if r["value"] is not None else "N/A"
        sa = f"{r['sector_avg']}{r['unit']}" if r["sector_avg"] is not None else "N/A"
        ua = f"{r['universe_avg']}{r['unit']}" if r["universe_avg"] is not None else "N/A"
        ratio_rows.append([r["metric"], v, sa, ua, f"{r['factor_score']:.0f}/100"])
    rt = Table(ratio_rows, colWidths=[160, 90, 90, 95, 95])
    rt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), blue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    elems.append(rt)

    # Technical Analysis
    ta = data["technical_analysis"]
    elems.append(Paragraph(f"Technical Analysis (Signal: {ta['overall_signal']} — Score {ta['technical_score']}/100)", h2))
    elems.append(Paragraph(
        f"RSI(14): <b>{ta.get('rsi_14')}</b> | MACD: <b>{ta.get('macd')}</b> | SMA 20/50/200: <b>{ta.get('sma_20')} / {ta.get('sma_50')} / {ta.get('sma_200')}</b> | "
        f"Volatility (20d): <b>{ta.get('volatility_20d')}%</b> | Crossover: <b>{ta.get('crossover')}</b>",
        body,
    ))

    # Peer Comparison
    elems.append(Paragraph("Peer Comparison", h2))
    p_rows = [["Company", "Price (₹)", "P/E", "ROE (%)", "Rev Growth (%)", "D/E"]]
    for p in data["peer_comparison"]:
        p_rows.append([
            p["symbol"],
            f"₹{p['last_price']:,.2f}" if p["last_price"] else "N/A",
            f"{p['pe_ratio']:.1f}x" if p["pe_ratio"] else "N/A",
            f"{p['roe']:.1f}%" if p["roe"] is not None else "N/A",
            f"{p['revenue_growth']:+.1f}%" if p["revenue_growth"] is not None else "N/A",
            f"{p['debt_to_equity']:.2f}" if p["debt_to_equity"] is not None else "N/A",
        ])
    pt = Table(p_rows, colWidths=[110, 90, 75, 80, 95, 80])
    pt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), light_bg),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ]))
    elems.append(pt)

    # News & Risks
    elems.append(Paragraph(f"News Sentiment Analysis ({data['news_analysis']['overall_sentiment']})", h2))
    for art in data["news_analysis"]["articles"][:4]:
        elems.append(Paragraph(f"• <b>[{art['sentiment']}]</b> {art['title']} <i>({art['source']})</i>", body))

    elems.append(Paragraph("Risk Analysis", h2))
    for rk in data["risk_analysis"]:
        elems.append(Paragraph(f"• {rk}", body))

    # ML Forecast
    ml = data.get("ml_forecast")
    if ml:
        elems.append(Paragraph(f"Illustrative ML Forecast ({ml['horizon_days']}-Day Horizon — {ml['best_model']})", h2))
        elems.append(Paragraph(
            f"Current Price: <b>₹{ml['current_price']:,.2f}</b> | Ensemble Forecast: <b>₹{ml['predicted_price']:,.2f} ({ml['return_pct']:+.2f}%)</b> | "
            f"Direction: <b>{ml['direction']}</b> | 80% Interval: <b>₹{ml['interval']['low']:,.2f} – ₹{ml['interval']['high']:,.2f}</b>.",
            body,
        ))

    # Conclusion & Disclaimer
    elems.append(Paragraph("Conclusion", h2))
    elems.append(Paragraph(data["conclusion"], body))
    elems.append(Spacer(1, 10))
    elems.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cbd5e1")))
    elems.append(Spacer(1, 4))
    elems.append(Paragraph(f"<b>Data Source:</b> {data['data_source']} | <b>Generated:</b> {data['generated_at']}", small))
    elems.append(Paragraph(data["disclaimer"], small))

    doc.build(elems)
