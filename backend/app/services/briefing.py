"""Personalized Daily Market Briefing Engine (AI-Generated from real per-user Watchlist, Portfolio, News & Market Data).
Includes HTML email template generation, optional SMTP delivery, local email preview archival,
and background scheduling support.
"""
import json
import os
import smtplib
from datetime import datetime, date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.config import DATA_DIR, INDICES
from app.models import (
    User, Company, Watchlist, Portfolio, PriceAlert, NewsArticle, EconomicEvent, DailyBriefing,
)
from app.services.market_data import get_prices_df
from app.services.indicators import analyze_technicals
from app.services.portfolio_risk import compute_portfolio_analytics

EMAIL_DIR = DATA_DIR / "briefing_emails"
EMAIL_DIR.mkdir(parents=True, exist_ok=True)


def _greeting_for_hour(first_name: str) -> str:
    hr = datetime.now().hour
    part = "Good morning" if hr < 12 else ("Good afternoon" if hr < 17 else "Good evening")
    return f"{part}, {first_name}."


def _sector_avg_change(db: Session, sector: str) -> Optional[float]:
    rows = db.query(Company).filter(Company.sector == sector, ~Company.symbol.startswith("^")).all()
    vals = [r.day_change_pct for r in rows if r.day_change_pct is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def generate_user_briefing(db: Session, user: User, force: bool = False) -> Dict[str, Any]:
    today = date.today()
    existing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == user.id, DailyBriefing.brief_date == today)
        .first()
    )
    if existing and not force:
        return serialize_briefing(existing)

    first_name = (user.first_name or (user.full_name or "Investor").split(" ", 1)[0]).strip()
    greeting = _greeting_for_hour(first_name)

    # 1. Market Summary (NIFTY 50, SENSEX, BANK NIFTY)
    market_summary: List[Dict[str, Any]] = []
    nifty_pct = 0.0
    for idx in INDICES:
        c = db.query(Company).filter(Company.symbol == idx["symbol"]).first()
        if not c:
            continue
        if idx["symbol"] == "^NSEI" and c.day_change_pct is not None:
            nifty_pct = float(c.day_change_pct)
        market_summary.append({
            "symbol": c.symbol,
            "name": idx["name"],
            "short": idx["short"],
            "price": round(float(c.last_price), 2) if c.last_price else None,
            "change_pct": round(float(c.day_change_pct), 2) if c.day_change_pct is not None else 0.0,
        })

    # 2. User's strictly isolated Watchlist & Portfolio
    wl_rows = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
    wl_symbols = [w.symbol for w in wl_rows]

    portfolio = db.query(Portfolio).filter(Portfolio.user_id == user.id).first()
    pf_data = compute_portfolio_analytics(db, portfolio) if portfolio else {
        "current_value": 0.0, "unrealized_pnl_pct": 0.0, "holdings": [],
        "sector_allocation": [], "risk_metrics": {"volatility_pct": 0.0},
    }
    holdings = pf_data.get("holdings", [])
    holding_symbols = [h["symbol"] for h in holdings]
    tracked_symbols = list(dict.fromkeys(wl_symbols + holding_symbols))

    # 3. Check news on user's watchlist/holdings
    news_hits = []
    if tracked_symbols:
        articles = (
            db.query(NewsArticle)
            .filter(NewsArticle.symbol.in_(tracked_symbols))
            .order_by(NewsArticle.published_at.desc())
            .limit(12)
            .all()
        )
        for a in articles:
            news_hits.append({
                "symbol": (a.symbol or "").replace(".NS", ""),
                "title": a.title,
                "source": a.source,
                "url": a.url,
                "sentiment": a.sentiment.label if a.sentiment else "Neutral",
            })
    companies_with_news = sorted({n["symbol"] for n in news_hits if n["symbol"]})
    negative_news = [n for n in news_hits if n["sentiment"] == "Negative"]

    # 4. Detect elevated volatility holdings & RSI extremes
    high_vol_holdings = []
    oversold_or_overbought = []
    for sym in tracked_symbols[:12]:
        df = get_prices_df(db, sym, "6m")
        if df.empty or len(df) < 25:
            continue
        tech = analyze_technicals(df)
        vol20 = tech.get("volatility_20d") or 0.0
        rsi = tech.get("rsi_14")
        short = sym.replace(".NS", "")
        if sym in holding_symbols and vol20 >= 22.0:
            high_vol_holdings.append({"symbol": sym, "short": short, "vol": round(vol20, 1)})
        if rsi is not None and (rsi <= 35 or rsi >= 68):
            oversold_or_overbought.append({"symbol": sym, "short": short, "rsi": round(rsi, 1), "state": "oversold" if rsi <= 35 else "overbought"})

    # 5. Triggered Alerts for THIS user
    triggered_alerts = db.query(PriceAlert).filter(
        PriceAlert.user_id == user.id,
        PriceAlert.triggered == True,
    ).all()

    # 6. Sector snapshots
    bank_chg = _sector_avg_change(db, "Banking & Finance")
    it_chg = _sector_avg_change(db, "Information Technology")
    energy_chg = _sector_avg_change(db, "Energy")

    # 7. Critical Attention Items (orange left-accent cards matching reference image)
    critical_items: List[Dict[str, Any]] = []

    sector_alloc = pf_data.get("sector_allocation", [])
    if sector_alloc and sector_alloc[0]["weight_pct"] >= 35:
        top = sector_alloc[0]
        critical_items.append({
            "severity": "critical",
            "title": f"{top['sector']} concentration at {top['weight_pct']:.1f}%",
            "subtitle": f"Portfolio exposure exceeds 35% threshold · ₹{top['value']:,.0f} allocated",
            "action_label": "Rebalance",
            "action_route": "/portfolio",
            "symbol": holdings[0]["symbol"] if holdings else "RELIANCE.NS",
        })

    if high_vol_holdings:
        hv = sorted(high_vol_holdings, key=lambda x: x["vol"], reverse=True)[0]
        critical_items.append({
            "severity": "critical",
            "title": f"{hv['short']} showing elevated volatility ({hv['vol']}%)",
            "subtitle": "20-day annualized volatility above large-cap comfort zone",
            "action_label": "Analyze",
            "action_route": "/analysis",
            "symbol": hv["symbol"],
        })

    if negative_news:
        nn = negative_news[0]
        critical_items.append({
            "severity": "warning",
            "title": f"Cautious headline on {nn['symbol']}",
            "subtitle": f"{nn['title'][:95]}{'…' if len(nn['title']) > 95 else ''}",
            "action_label": "View News",
            "action_route": "/news",
            "symbol": f"{nn['symbol']}.NS",
        })

    if triggered_alerts:
        al = triggered_alerts[0]
        critical_items.append({
            "severity": "critical",
            "title": f"Smart alert triggered: {al.symbol.replace('.NS', '')}",
            "subtitle": f"{al.alert_type} threshold {al.threshold} reached",
            "action_label": "Review",
            "action_route": "/portfolio",
            "symbol": al.symbol,
        })

    if oversold_or_overbought and len(critical_items) < 4:
        sig = oversold_or_overbought[0]
        critical_items.append({
            "severity": "warning",
            "title": f"{sig['short']} RSI(14) at {sig['rsi']} ({sig['state']})",
            "subtitle": "Momentum indicator reached a notable technical extreme",
            "action_label": "Inspect",
            "action_route": "/analysis",
            "symbol": sig["symbol"],
        })

    # Fallback helpful card for brand-new empty accounts
    if not critical_items:
        critical_items.append({
            "severity": "info",
            "title": "Build your personalized research feed",
            "subtitle": "Add stocks to your watchlist or portfolio to unlock volatility & news alerts",
            "action_label": "Explore",
            "action_route": "/",
            "symbol": "RELIANCE.NS",
        })

    # 8. Today's Research Highlights
    highlights: List[Dict[str, str]] = [
        {
            "category": "NIFTY 50",
            "text": f"Benchmark is {'advancing' if nifty_pct >= 0 else 'easing'} ({nifty_pct:+.2f}%) in the latest session.",
        },
        {
            "category": "Your watchlist",
            "text": (
                f"{len(companies_with_news)} tracked compan{'y has' if len(companies_with_news) == 1 else 'ies have'} "
                f"published relevant news ({', '.join(companies_with_news[:4])})."
                if companies_with_news
                else f"Tracking {len(wl_symbols)} watchlist stock(s); no breaking negative news detected."
            ),
        },
        {
            "category": "Banking sector",
            "text": (
                f"Banking & Finance peers averaged {bank_chg:+.2f}% today."
                if bank_chg is not None
                else "Banking sector tracking steady."
            ) + (f" IT sector averaged {it_chg:+.2f}%." if it_chg is not None else ""),
        },
        {
            "category": "Portfolio",
            "text": (
                f"{len(high_vol_holdings)} holding(s) experienced elevated 20D volatility "
                f"({', '.join(x['short'] for x in high_vol_holdings[:3])})."
                if high_vol_holdings
                else (
                    f"All {len(holdings)} holdings are currently trading within normal volatility bands."
                    if holdings
                    else "No active portfolio holdings yet — use Quick Paper Trade to start tracking."
                )
            ),
        },
    ]

    # 9. Today's Research Priorities (numbered list)
    priorities: List[Dict[str, str]] = []
    if companies_with_news:
        priorities.append({
            "priority": 1,
            "title": f"Review recent announcements for {', '.join(companies_with_news[:3])}",
            "detail": f"{len(news_hits)} news item(s) matched your watchlist & holdings.",
            "route": "/news",
        })
    else:
        priorities.append({
            "priority": 1,
            "title": "Scan upcoming RBI & macro calendar events",
            "detail": "Stay ahead of high-impact rate, inflation, and earnings catalysts.",
            "route": "/news",
        })

    it_owned = [h["short_symbol"] for h in holdings if h.get("sector") == "Information Technology"]
    if it_owned:
        priorities.append({
            "priority": 2,
            "title": f"Check performance of your IT holdings ({', '.join(it_owned)})",
            "detail": f"IT sector peers moved {it_chg:+.2f}% in the latest session." if it_chg is not None else "Review valuations & RSI.",
            "route": "/compare",
        })
    elif energy_chg is not None:
        priorities.append({
            "priority": 2,
            "title": "Check Energy & large-cap sector leadership",
            "detail": f"Energy peers averaged {energy_chg:+.2f}%; compare against NIFTY 50.",
            "route": "/compare",
        })

    if sector_alloc:
        top = sector_alloc[0]
        priorities.append({
            "priority": 3,
            "title": "Review your portfolio's sector concentration",
            "detail": f"Top exposure is {top['sector']} at {top['weight_pct']:.1f}% (volatility {pf_data.get('risk_metrics', {}).get('volatility_pct', 0)}%).",
            "route": "/portfolio",
        })
    else:
        priorities.append({
            "priority": 3,
            "title": "Run the Natural Language Stock Screener",
            "detail": "Discover low-debt, high-ROE NSE compounders to seed your watchlist.",
            "route": "/screener",
        })

    # Upcoming macro event teaser
    next_ev = db.query(EconomicEvent).filter(EconomicEvent.event_date >= today).order_by(EconomicEvent.event_date.asc()).first()
    if next_ev:
        highlights.append({
            "category": "Macro watch",
            "text": f"Next key event: {next_ev.title} ({next_ev.event_date.isoformat()}, {next_ev.impact} impact).",
        })

    # Headline sentence matching reference image tone
    dir_word = "opening higher" if nifty_pct >= 0.05 else ("opening lower" if nifty_pct <= -0.05 else "opening flat")
    real_attention = len([c for c in critical_items if c["severity"] != "info"])
    vol_note = "Volatility is elevated." if high_vol_holdings else "Volatility is easing."
    headline = (
        f"Markets are {dir_word} — NIFTY 50 {nifty_pct:+.2f}% — "
        + (f"and you have {real_attention} item{'s' if real_attention != 1 else ''} that need attention. " if real_attention else "your holdings look calm today. ")
        + vol_note
    )

    if existing:
        rec = existing
    else:
        rec = DailyBriefing(user_id=user.id, brief_date=today)
        db.add(rec)

    rec.greeting = greeting
    rec.headline = headline
    rec.portfolio_value = float(pf_data.get("current_value") or 0.0)
    rec.portfolio_pnl_pct = float(pf_data.get("unrealized_pnl_pct") or 0.0)
    rec.attention_count = real_attention
    rec.market_summary_json = json.dumps(market_summary)
    rec.highlights_json = json.dumps(highlights)
    rec.critical_items_json = json.dumps(critical_items)
    rec.priorities_json = json.dumps(priorities)
    rec.created_at = datetime.utcnow()
    db.commit()
    db.refresh(rec)

    # Render HTML email preview silently so it's always ready
    preview_path = _save_email_preview(rec, user)
    rec.email_preview_path = str(preview_path)
    db.commit()

    return serialize_briefing(rec)


def serialize_briefing(b: DailyBriefing) -> Dict[str, Any]:
    return {
        "id": b.id,
        "user_id": b.user_id,
        "brief_date": b.brief_date.isoformat(),
        "greeting": b.greeting,
        "headline": b.headline,
        "portfolio_value": round(float(b.portfolio_value or 0.0), 2),
        "portfolio_pnl_pct": round(float(b.portfolio_pnl_pct or 0.0), 2),
        "attention_count": b.attention_count,
        "market_summary": json.loads(b.market_summary_json or "[]"),
        "highlights": json.loads(b.highlights_json or "[]"),
        "critical_items": json.loads(b.critical_items_json or "[]"),
        "priorities": json.loads(b.priorities_json or "[]"),
        "email_sent": bool(b.email_sent),
        "email_sent_at": b.email_sent_at.isoformat() if b.email_sent_at else None,
        "email_preview_url": f"/api/briefing/email-preview/{b.id}",
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


def render_briefing_email_html(b: DailyBriefing, user: User) -> str:
    ms = json.loads(b.market_summary_json or "[]")
    hl = json.loads(b.highlights_json or "[]")
    crit = json.loads(b.critical_items_json or "[]")
    prio = json.loads(b.priorities_json or "[]")

    idx_cells = "".join(
        f"<td style='padding:8px 12px;background:#0f172a;border-radius:8px;color:#e2e8f0;font-family:monospace;font-size:12px'>"
        f"<div style='color:#94a3b8;font-size:10px'>{m['name']}</div>"
        f"<div style='font-weight:bold;color:{'#10b981' if m['change_pct']>=0 else '#f43f5e'}'>{m['change_pct']:+.2f}%</div>"
        f"</td>"
        for m in ms
    )
    hl_rows = "".join(
        f"<li style='margin:6px 0;color:#cbd5e1;font-size:13px'><strong style='color:#fff'>{h['category']}:</strong> {h['text']}</li>"
        for h in hl
    )
    crit_rows = "".join(
        f"<div style='border-left:3px solid #f97316;background:#111827;padding:10px 14px;border-radius:6px;margin:8px 0'>"
        f"<div style='color:#fff;font-weight:600;font-size:13px'>{c['title']}</div>"
        f"<div style='color:#94a3b8;font-size:12px;margin-top:2px'>{c['subtitle']}</div>"
        f"</div>"
        for c in crit
    )
    prio_rows = "".join(
        f"<li style='margin:6px 0;color:#e2e8f0;font-size:13px'><strong>{p['title']}</strong><br/><span style='color:#94a3b8;font-size:12px'>{p['detail']}</span></li>"
        for p in prio
    )
    return f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#080c14;font-family:Inter,Arial,sans-serif;color:#e2e8f0">
  <div style="max-width:600px;margin:0 auto;background:#0d1321;border:1px solid #1e293b;border-radius:16px;overflow:hidden">
    <div style="background:linear-gradient(135deg,#1d4ed8,#0e7490);padding:24px">
      <div style="font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:#bae6fd">{b.brief_date.strftime('%B %d, %Y')} · StockSense AI Morning Brief</div>
      <h1 style="margin:8px 0 4px;font-size:26px;color:#fff">{b.greeting}</h1>
      <p style="margin:0;font-size:13px;color:#e0f2fe">{b.headline}</p>
    </div>
    <div style="padding:20px 24px">
      <table style="width:100%;border-spacing:8px 0;margin-bottom:16px"><tr>{idx_cells}</tr></table>
      <h3 style="color:#f97316;font-size:11px;letter-spacing:1px;text-transform:uppercase;margin:18px 0 6px">Needs Attention</h3>
      {crit_rows}
      <h3 style="color:#38bdf8;font-size:11px;letter-spacing:1px;text-transform:uppercase;margin:18px 0 6px">Today's Research Highlights</h3>
      <ul style="padding-left:18px;margin:0">{hl_rows}</ul>
      <h3 style="color:#a3e635;font-size:11px;letter-spacing:1px;text-transform:uppercase;margin:18px 0 6px">Today's Research Priorities</h3>
      <ol style="padding-left:18px;margin:0">{prio_rows}</ol>
      <p style="margin-top:24px;padding-top:14px;border-top:1px solid #1e293b;font-size:11px;color:#64748b">
        Prepared exclusively for {user.full_name} ({user.email}) by StockSense AI. Educational research only — not SEBI investment advice.
      </p>
    </div>
  </div>
</body></html>"""


def _save_email_preview(b: DailyBriefing, user: User) -> Path:
    html_str = render_briefing_email_html(b, user)
    out = EMAIL_DIR / f"brief_u{user.id}_{b.brief_date.isoformat()}.html"
    out.write_text(html_str, encoding="utf-8")
    return out


def send_briefing_email(db: Session, b: DailyBriefing, user: User) -> Dict[str, Any]:
    html_body = render_briefing_email_html(b, user)
    preview_path = _save_email_preview(b, user)
    b.email_preview_path = str(preview_path)

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user or "briefings@stocksense.ai")

    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"StockSense AI Morning Brief — {b.brief_date.strftime('%b %d, %Y')}"
            msg["From"] = smtp_from
            msg["To"] = user.email
            msg.attach(MIMEText(html_body, "html"))
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_from, [user.email], msg.as_string())
            b.email_sent = True
            b.email_sent_at = datetime.utcnow()
            db.commit()
            return {
                "mode": "smtp_sent",
                "message": f"Morning Brief emailed to {user.email}.",
                "preview_url": f"/api/briefing/email-preview/{b.id}",
            }
        except Exception as exc:
            db.commit()
            return {
                "mode": "preview_saved",
                "message": f"SMTP error ({exc}); HTML email preview saved locally.",
                "preview_url": f"/api/briefing/email-preview/{b.id}",
            }

    b.email_sent = True
    b.email_sent_at = datetime.utcnow()
    db.commit()
    return {
        "mode": "preview_saved",
        "message": f"Email preview generated for {user.email} (add SMTP_HOST/SMTP_USER/SMTP_PASSWORD in .env for live inbox delivery).",
        "preview_url": f"/api/briefing/email-preview/{b.id}",
    }
