"""Fundamental analysis, factor scoring (Stock vs Sector vs Universe), health radar & AI explanations."""
from typing import Dict, Any, List, Optional
import numpy as np
from sqlalchemy.orm import Session
from app.models import Company, FinancialStatement


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(x)))


def _mean_valid(vals: List[Optional[float]]) -> Optional[float]:
    clean = [float(v) for v in vals if v is not None and not np.isnan(v) and not np.isinf(v)]
    return round(float(np.mean(clean)), 2) if clean else None


def _score_metric(val: Optional[float], ref: Optional[float], higher_is_better: bool = True) -> float:
    if val is None or ref is None or ref == 0:
        return 50.0
    ratio = (val / ref) if higher_is_better else (ref / max(abs(val), 1e-4))
    score = 50.0 + (ratio - 1.0) * 35.0
    return round(_clamp(score, 8.0, 96.0), 1)


def compute_fundamental_analysis(db: Session, company: Company) -> Dict[str, Any]:
    all_companies = db.query(Company).filter(Company.last_price.isnot(None)).all()
    sector_peers = [c for c in all_companies if c.sector == company.sector] or all_companies

    metrics_spec = [
        ("P/E Ratio", "pe_ratio", False, "x", "Stock valuation relative to trailing earnings"),
        ("Forward P/E", "forward_pe", False, "x", "Valuation relative to expected earnings"),
        ("P/B Ratio", "pb_ratio", False, "x", "Price relative to book value per share"),
        ("P/S Ratio", "ps_ratio", False, "x", "Price relative to annual revenue per share"),
        ("EV / EBITDA", "ev_to_ebitda", False, "x", "Enterprise value multiple of operating cash profit"),
        ("EPS (TTM)", "eps", True, "₹", "Net profit attributable per share"),
        ("ROE (%)", "roe", True, "%", "Return generated on shareholders' equity"),
        ("ROCE (%)", "roce", True, "%", "Return on total capital employed"),
        ("Revenue Growth (%)", "revenue_growth", True, "%", "Year-over-year top-line business growth"),
        ("Earnings Growth (%)", "earnings_growth", True, "%", "Year-over-year net profit expansion"),
        ("Net Profit Margin (%)", "net_profit_margin", True, "%", "Bottom-line profitability per rupee of sales"),
        ("Operating Margin (%)", "operating_margin", True, "%", "Core operational profitability before interest & tax"),
        ("Debt-to-Equity", "debt_to_equity", False, "x", "Financial leverage relative to equity"),
        ("Current Ratio", "current_ratio", True, "x", "Short-term liquidity coverage"),
        ("Dividend Yield (%)", "dividend_yield", True, "%", "Annual dividend payout as % of share price"),
        ("Beta", "beta", False, "", "Price sensitivity relative to broader market"),
    ]

    factor_breakdown = []
    weights_map = {
        "pe_ratio": 0.12, "forward_pe": 0.08, "pb_ratio": 0.07, "ps_ratio": 0.04,
        "ev_to_ebitda": 0.06, "eps": 0.05, "roe": 0.12, "roce": 0.10,
        "revenue_growth": 0.10, "earnings_growth": 0.06, "net_profit_margin": 0.07,
        "operating_margin": 0.04, "debt_to_equity": 0.05, "current_ratio": 0.02,
        "dividend_yield": 0.01, "beta": 0.01,
    }

    weighted_sum = 0.0
    total_w = 0.0
    global_weighted = 0.0

    for label, field, higher_better, unit, desc in metrics_spec:
        val = getattr(company, field, None)
        sec_avg = _mean_valid([getattr(c, field, None) for c in sector_peers])
        uni_avg = _mean_valid([getattr(c, field, None) for c in all_companies])
        f_score = _score_metric(val, sec_avg, higher_better)
        g_score = _score_metric(val, uni_avg, higher_better)
        w = weights_map.get(field, 0.05)
        contrib = round((f_score - 50.0) * w, 2)
        weighted_sum += f_score * w
        global_weighted += g_score * w
        total_w += w

        factor_breakdown.append({
            "metric": label,
            "key": field,
            "value": round(float(val), 2) if val is not None else None,
            "sector_avg": sec_avg,
            "universe_avg": uni_avg,
            "unit": unit,
            "description": desc,
            "higher_is_better": higher_better,
            "factor_score": f_score,
            "factor_weight": round(w * 100, 1),
            "factor_contrib": contrib,
        })

    sector_score = round(_clamp(weighted_sum / max(total_w, 1e-6)), 1)
    global_score = round(_clamp(global_weighted / max(total_w, 1e-6)), 1)

    # Company Health Radar (0–100 across 6 axes matching Image 1)
    value_score = round(np.mean([
        _score_metric(company.pe_ratio, _mean_valid([c.pe_ratio for c in sector_peers]), False),
        _score_metric(company.pb_ratio, _mean_valid([c.pb_ratio for c in sector_peers]), False),
    ]), 1)
    profitability_score = round(np.mean([
        _score_metric(company.roe, _mean_valid([c.roe for c in sector_peers]), True),
        _score_metric(company.net_profit_margin, _mean_valid([c.net_profit_margin for c in sector_peers]), True),
    ]), 1)
    growth_score = round(np.mean([
        _score_metric(company.revenue_growth, _mean_valid([c.revenue_growth for c in sector_peers]), True),
        _score_metric(company.earnings_growth, _mean_valid([c.earnings_growth for c in sector_peers]), True),
    ]), 1)
    balance_score = round(np.mean([
        _score_metric(company.debt_to_equity, _mean_valid([c.debt_to_equity for c in sector_peers]), False),
        _score_metric(company.current_ratio, _mean_valid([c.current_ratio for c in sector_peers]), True),
    ]), 1)
    div_score = round(_clamp(30 + (company.dividend_yield or 0) * 18), 1)
    outlook_score = round(_clamp((growth_score * 0.5 + profitability_score * 0.3 + value_score * 0.2)), 1)

    health_radar = [
        {"subject": "Past Performance", "score": round((profitability_score + balance_score) / 2, 1)},
        {"subject": "Future Outlook", "score": outlook_score},
        {"subject": "Value", "score": value_score},
        {"subject": "Dividends", "score": div_score},
        {"subject": "Profitability", "score": profitability_score},
        {"subject": "Growth", "score": growth_score},
    ]

    # Financial statements (annual & quarterly)
    annual = (
        db.query(FinancialStatement)
        .filter(FinancialStatement.company_id == company.id, FinancialStatement.period_type == "annual")
        .order_by(FinancialStatement.period_end.asc())
        .all()
    )
    quarterly = (
        db.query(FinancialStatement)
        .filter(FinancialStatement.company_id == company.id, FinancialStatement.period_type == "quarterly")
        .order_by(FinancialStatement.period_end.asc())
        .all()
    )

    def _ser_stmt(s: FinancialStatement) -> dict:
        return {
            "period_end": s.period_end.isoformat(),
            "revenue": s.revenue,
            "operating_income": s.operating_income,
            "ebitda": s.ebitda,
            "net_income": s.net_income,
            "eps": s.eps,
            "total_assets": s.total_assets,
            "total_liabilities": s.total_liabilities,
            "total_equity": s.total_equity,
            "total_debt": s.total_debt,
            "cash_and_equivalents": s.cash_and_equivalents,
            "operating_cash_flow": s.operating_cash_flow,
            "free_cash_flow": s.free_cash_flow,
        }

    # Build grounded AI explanation using ONLY real calculated metrics
    ai_points = []
    if company.revenue_growth is not None:
        tone = "solid" if company.revenue_growth >= 10 else ("moderate" if company.revenue_growth >= 0 else "contracting")
        ai_points.append(f"Revenue growth stands at {company.revenue_growth:+.1f}% YoY, reflecting {tone} top-line momentum.")
    if company.roe is not None or company.net_profit_margin is not None:
        parts = []
        if company.roe is not None:
            parts.append(f"ROE of {company.roe:.1f}%")
        if company.roce is not None:
            parts.append(f"ROCE of {company.roce:.1f}%")
        if company.net_profit_margin is not None:
            parts.append(f"net profit margin of {company.net_profit_margin:.1f}%")
        ai_points.append(f"Profitability metrics show {', '.join(parts)}.")
    if company.pe_ratio is not None:
        sec_pe = _mean_valid([c.pe_ratio for c in sector_peers])
        rel = ""
        if sec_pe:
            rel = "above" if company.pe_ratio > sec_pe * 1.1 else ("below" if company.pe_ratio < sec_pe * 0.9 else "broadly inline with")
            rel = f" ({rel} the {company.sector} average of {sec_pe:.1f}x)"
        ai_points.append(f"On valuation, the stock trades at {company.pe_ratio:.1f}x trailing earnings{rel}.")
    if company.debt_to_equity is not None:
        lev = "conservative" if company.debt_to_equity < 0.5 else ("manageable" if company.debt_to_equity < 1.2 else "elevated")
        ai_points.append(f"Financial leverage is {lev} with a Debt-to-Equity ratio of {company.debt_to_equity:.2f}x.")

    ai_explanation = (
        f"{company.name} ({company.short_symbol}) scores {sector_score:.1f}/100 against {company.sector} peers "
        f"and {global_score:.1f}/100 across the tracked NSE universe. "
        + " ".join(ai_points)
        + " These metrics should be evaluated alongside technical trends, news sentiment, and business risks before making any investment decision."
    )

    health_label = "Strong" if sector_score >= 65 else ("Moderate" if sector_score >= 45 else "Cautious")

    # Quarterly Results Analyzer (QoQ & YoY delta)
    quarterly_analysis = _analyze_quarters(quarterly)

    return {
        "symbol": company.symbol,
        "short_symbol": company.short_symbol,
        "name": company.name,
        "sector": company.sector,
        "industry": company.industry,
        "last_price": company.last_price,
        "market_cap": company.market_cap,
        "sector_score": sector_score,
        "global_score": global_score,
        "health_label": health_label,
        "health_radar": health_radar,
        "factor_breakdown": factor_breakdown,
        "annual_financials": [_ser_stmt(s) for s in annual],
        "quarterly_financials": [_ser_stmt(s) for s in quarterly],
        "quarterly_analysis": quarterly_analysis,
        "ai_explanation": ai_explanation,
        "data_source": company.data_source,
        "updated_at": company.updated_at.isoformat() if company.updated_at else None,
    }


def _analyze_quarters(quarterly: List[FinancialStatement]) -> Dict[str, Any]:
    if not quarterly:
        return {"available": False, "summary": "Quarterly filing details are not currently cached for this ticker.", "highlights": []}
    latest = quarterly[-1]
    prev = quarterly[-2] if len(quarterly) >= 2 else None
    yoy = quarterly[-5] if len(quarterly) >= 5 else None

    highlights = []
    rev_qoq = None
    pat_qoq = None
    rev_yoy = None
    pat_yoy = None
    if prev and latest.revenue and prev.revenue:
        rev_qoq = round((latest.revenue - prev.revenue) / abs(prev.revenue) * 100, 2)
        highlights.append(f"Latest quarter revenue changed {rev_qoq:+.1f}% QoQ.")
    if prev and latest.net_income is not None and prev.net_income:
        pat_qoq = round((latest.net_income - prev.net_income) / abs(prev.net_income) * 100, 2)
        highlights.append(f"Net profit changed {pat_qoq:+.1f}% QoQ.")
    if yoy and latest.revenue and yoy.revenue:
        rev_yoy = round((latest.revenue - yoy.revenue) / abs(yoy.revenue) * 100, 2)
        highlights.append(f"On a YoY basis, revenue moved {rev_yoy:+.1f}%.")
    if yoy and latest.net_income is not None and yoy.net_income:
        pat_yoy = round((latest.net_income - yoy.net_income) / abs(yoy.net_income) * 100, 2)
        highlights.append(f"YoY net profit moved {pat_yoy:+.1f}%.")

    margin = None
    if latest.revenue and latest.net_income is not None:
        margin = round(latest.net_income / latest.revenue * 100, 2)
        highlights.append(f"Quarterly net margin stands at {margin:.1f}%.")

    summary = (
        f"Quarter ended {latest.period_end.isoformat()}: "
        + (" ".join(highlights) if highlights else "Financial figures recorded; awaiting comparative baseline quarters.")
    )
    return {
        "available": True,
        "latest_period": latest.period_end.isoformat(),
        "revenue_qoq_pct": rev_qoq,
        "net_income_qoq_pct": pat_qoq,
        "revenue_yoy_pct": rev_yoy,
        "net_income_yoy_pct": pat_yoy,
        "net_margin_pct": margin,
        "highlights": highlights,
        "summary": summary,
    }
