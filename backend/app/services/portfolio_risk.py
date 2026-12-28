"""Portfolio Analytics & Risk Engine: Volatility, Beta vs NIFTY 50, Max Drawdown, Sharpe Ratio, Sector Concentration."""
from typing import Dict, Any, List
from datetime import date, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.models import Portfolio, Company
from app.services.market_data import get_prices_df


def compute_portfolio_analytics(db: Session, portfolio: Portfolio) -> Dict[str, Any]:
    holdings = portfolio.holdings
    if not holdings:
        return {
            "total_invested": 0.0,
            "current_value": 0.0,
            "cash_balance": round(portfolio.cash_balance, 2),
            "account_value": round(portfolio.cash_balance, 2),
            "unrealized_pnl": 0.0,
            "unrealized_pnl_pct": 0.0,
            "day_change": 0.0,
            "holdings": [],
            "sector_allocation": [],
            "performance_series": [],
            "risk_metrics": {"volatility_pct": 0, "beta": 1.0, "max_drawdown_pct": 0, "sharpe_ratio": 0, "concentration_hhi": 0, "risk_level": "Low"},
            "ai_insights": ["Add holdings to your portfolio to unlock sector concentration, beta, Sharpe ratio, and drawdown diagnostics."],
        }

    total_invested = 0.0
    current_value = 0.0
    day_change_total = 0.0
    sector_totals: Dict[str, float] = {}
    enriched = []
    returns_frames: Dict[str, pd.Series] = {}
    value_weights: Dict[str, float] = {}

    for h in holdings:
        comp = db.query(Company).filter(Company.symbol == h.symbol).first()
        ltp = comp.last_price if comp and comp.last_price else h.purchase_price
        prev = comp.prev_close if comp and comp.prev_close else ltp
        inv = h.quantity * h.purchase_price
        cur = h.quantity * ltp
        pnl = cur - inv
        pnl_pct = (pnl / max(inv, 1e-6)) * 100.0
        dchg = h.quantity * (ltp - prev)
        sector = comp.sector if comp else "Diversified"

        total_invested += inv
        current_value += cur
        day_change_total += dchg
        sector_totals[sector] = sector_totals.get(sector, 0.0) + cur
        value_weights[h.symbol] = value_weights.get(h.symbol, 0.0) + cur

        df = get_prices_df(db, h.symbol, "1y")
        if not df.empty and len(df) > 20:
            s = df.set_index("date")["close"].pct_change().dropna()
            returns_frames[h.symbol] = s

        enriched.append({
            "id": h.id,
            "symbol": h.symbol,
            "short_symbol": comp.short_symbol if comp else h.symbol.replace(".NS", ""),
            "name": comp.name if comp else h.symbol,
            "sector": sector,
            "quantity": h.quantity,
            "purchase_price": round(h.purchase_price, 2),
            "purchase_date": h.purchase_date.isoformat(),
            "current_price": round(ltp, 2),
            "invested": round(inv, 2),
            "current_value": round(cur, 2),
            "unrealized_pnl": round(pnl, 2),
            "unrealized_pnl_pct": round(pnl_pct, 2),
            "day_change": round(dchg, 2),
            "day_change_pct": round(((ltp - prev) / max(prev, 1e-6)) * 100.0, 2),
            "notes": h.notes or "",
        })

    for item in enriched:
        item["weight_pct"] = round((item["current_value"] / max(current_value, 1e-6)) * 100.0, 2)
    enriched.sort(key=lambda x: x["current_value"], reverse=True)

    sector_alloc = sorted(
        [{
            "sector": sec,
            "value": round(val, 2),
            "weight_pct": round((val / max(current_value, 1e-6)) * 100.0, 2),
        } for sec, val in sector_totals.items()],
        key=lambda x: x["value"],
        reverse=True,
    )

    # Risk metrics from daily weighted portfolio returns
    volatility_pct = 14.0
    beta = 1.0
    max_dd_pct = -8.0
    sharpe = 0.0
    perf_series = []

    if returns_frames:
        ret_df = pd.DataFrame(returns_frames).dropna(how="all").fillna(0.0)
        weights_arr = np.array([value_weights.get(col, 0.0) / max(current_value, 1e-6) for col in ret_df.columns])
        port_ret = ret_df.values @ weights_arr
        port_series = pd.Series(port_ret, index=ret_df.index)

        volatility_pct = float(port_series.std() * np.sqrt(252) * 100.0)
        ann_ret = float(port_series.mean() * 252 * 100.0)
        rf = 6.5  # India 10Y / T-bill proxy risk-free rate
        sharpe = (ann_ret - rf) / max(volatility_pct, 1e-4)

        cum = (1.0 + port_series).cumprod()
        peak = cum.cummax()
        dd = (cum - peak) / peak
        max_dd_pct = float(dd.min() * 100.0)

        # Build historical equity curve scaled to current_value
        scaled = cum / float(cum.iloc[-1]) * current_value
        for dt, val in scaled.tail(180).items():
            perf_series.append({"date": dt.isoformat() if hasattr(dt, "isoformat") else str(dt), "value": round(float(val), 2)})

        # Beta vs NIFTY 50
        nifty_df = get_prices_df(db, "^NSEI", "1y")
        if not nifty_df.empty and len(nifty_df) > 30:
            n_ret = nifty_df.set_index("date")["close"].pct_change().dropna()
            aligned = pd.concat([port_series.rename("p"), n_ret.rename("m")], axis=1).dropna()
            if len(aligned) > 20 and aligned["m"].var() > 1e-8:
                beta = float(aligned["p"].cov(aligned["m"]) / aligned["m"].var())

    # HHI concentration index (0..10000)
    hhi = sum((s["weight_pct"]) ** 2 for s in sector_alloc)
    top_sector = sector_alloc[0] if sector_alloc else None
    risk_level = "High" if (volatility_pct > 24 or hhi > 4500) else ("Moderate" if (volatility_pct > 15 or hhi > 2800) else "Low–Moderate")

    ai_insights = []
    if top_sector and top_sector["weight_pct"] >= 35:
        ai_insights.append(
            f"Concentration Alert: Your portfolio has {top_sector['weight_pct']:.1f}% exposure to {top_sector['sector']}. "
            f"Consider diversifying across uncorrelated sectors to dampen industry-specific drawdowns."
        )
    else:
        ai_insights.append("Diversification looks balanced across multiple sectors, reducing single-sector concentration risk.")
    ai_insights.append(
        f"Portfolio annualized volatility is {volatility_pct:.1f}% with a Beta of {beta:.2f} relative to NIFTY 50 "
        f"and a historical max drawdown of {max_dd_pct:.1f}%."
    )
    if sharpe >= 1.0:
        ai_insights.append(f"Risk-adjusted return is strong (Sharpe ratio {sharpe:.2f} vs 6.5% risk-free proxy).")
    elif sharpe >= 0.3:
        ai_insights.append(f"Risk-adjusted return is moderate (Sharpe ratio {sharpe:.2f} vs 6.5% risk-free proxy).")
    else:
        ai_insights.append(f"Sharpe ratio ({sharpe:.2f}) indicates returns have lagged volatility relative to risk-free benchmarks.")

    total_pnl = current_value - total_invested
    total_pnl_pct = (total_pnl / max(total_invested, 1e-6)) * 100.0

    return {
        "total_invested": round(total_invested, 2),
        "current_value": round(current_value, 2),
        "cash_balance": round(portfolio.cash_balance, 2),
        "account_value": round(current_value + portfolio.cash_balance, 2),
        "unrealized_pnl": round(total_pnl, 2),
        "unrealized_pnl_pct": round(total_pnl_pct, 2),
        "day_change": round(day_change_total, 2),
        "day_change_pct": round((day_change_total / max(current_value, 1e-6)) * 100.0, 2),
        "holdings": enriched,
        "sector_allocation": sector_alloc,
        "performance_series": perf_series,
        "risk_metrics": {
            "volatility_pct": round(volatility_pct, 2),
            "beta": round(beta, 2),
            "max_drawdown_pct": round(max_dd_pct, 2),
            "sharpe_ratio": round(sharpe, 2),
            "concentration_hhi": round(hhi, 0),
            "risk_level": risk_level,
        },
        "ai_insights": ai_insights,
    }
