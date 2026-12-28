"""Real NSE market data ingestion & SQLite caching via yfinance (with optional Upstox adapter)."""
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional
import math
import pandas as pd
import numpy as np
import yfinance as yf
from sqlalchemy.orm import Session
from app.config import DEFAULT_STOCK_UNIVERSE, INDICES, SYMBOL_ALIASES
from app.models import Company, StockPrice, FinancialStatement, StockIndicator
from app.services.indicators import compute_indicators_df


def normalize_symbol(raw: str) -> str:
    s = (raw or "").strip().upper()
    if s in SYMBOL_ALIASES:
        return SYMBOL_ALIASES[s]
    if s.startswith("^") or s.endswith(".NS") or s.endswith(".BO"):
        return s
    return f"{s}.NS"


def _num(val, scale: float = 1.0, ndigits: int = 2) -> Optional[float]:
    if val is None:
        return None
    try:
        v = float(val)
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v * scale, ndigits)
    except Exception:
        return None


def _pick_row(df: pd.DataFrame, col, names: List[str]) -> Optional[float]:
    if df is None or df.empty:
        return None
    idx_map = {str(k).strip().lower(): k for k in df.index}
    for name in names:
        key = idx_map.get(name.lower())
        if key is not None:
            try:
                v = df.loc[key, col]
                return _num(v, 1.0, 2)
            except Exception:
                continue
    return None


def sync_company_from_yfinance(db: Session, meta: Dict[str, str], period: str = "5y", include_financials: bool = True) -> Optional[Company]:
    symbol = meta["symbol"]
    company = db.query(Company).filter(Company.symbol == symbol).first()
    if not company:
        company = Company(
            symbol=symbol,
            short_symbol=meta.get("short", symbol.replace(".NS", "").replace("^", "")),
            name=meta.get("name", symbol),
            sector=meta.get("sector", "Diversified"),
            industry=meta.get("industry", "General"),
            exchange=meta.get("exchange", "NSE"),
            currency="INR",
        )
        db.add(company)
        db.commit()
        db.refresh(company)

    try:
        tk = yf.Ticker(symbol)
        hist = tk.history(period=period, interval="1d", auto_adjust=False)
        if hist is None or hist.empty:
            return company

        hist = hist.reset_index()
        date_col = "Date" if "Date" in hist.columns else hist.columns[0]
        hist["date"] = pd.to_datetime(hist[date_col]).dt.date
        hist = hist.rename(columns={
            "Open": "open", "High": "high", "Low": "low",
            "Close": "close", "Adj Close": "adj_close", "Volume": "volume",
        })
        if "adj_close" not in hist.columns:
            hist["adj_close"] = hist["close"]
        hist = hist.dropna(subset=["close"]).drop_duplicates(subset=["date"], keep="last").sort_values("date")

        # Update StockPrice rows efficiently
        existing_dates = {
            r[0] for r in db.query(StockPrice.date).filter(StockPrice.company_id == company.id).all()
        }
        new_prices = []
        for _, row in hist.iterrows():
            dt = row["date"]
            if dt in existing_dates:
                continue
            new_prices.append(StockPrice(
                company_id=company.id,
                symbol=symbol,
                date=dt,
                open=float(row["open"] if pd.notna(row["open"]) else row["close"]),
                high=float(row["high"] if pd.notna(row["high"]) else row["close"]),
                low=float(row["low"] if pd.notna(row["low"]) else row["close"]),
                close=float(row["close"]),
                adj_close=float(row["adj_close"] if pd.notna(row["adj_close"]) else row["close"]),
                volume=float(row["volume"] if pd.notna(row["volume"]) else 0.0),
            ))
        if new_prices:
            db.bulk_save_objects(new_prices)

        # Always refresh the latest bar
        last = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) >= 2 else last
        last_dt = last["date"]
        existing_last = db.query(StockPrice).filter(StockPrice.company_id == company.id, StockPrice.date == last_dt).first()
        if existing_last:
            existing_last.open = float(last["open"] if pd.notna(last["open"]) else last["close"])
            existing_last.high = float(last["high"] if pd.notna(last["high"]) else last["close"])
            existing_last.low = float(last["low"] if pd.notna(last["low"]) else last["close"])
            existing_last.close = float(last["close"])
            existing_last.adj_close = float(last["adj_close"] if pd.notna(last["adj_close"]) else last["close"])
            existing_last.volume = float(last["volume"] if pd.notna(last["volume"]) else 0.0)

        company.last_price = _num(last["close"])
        company.prev_close = _num(prev["close"])
        company.day_change = _num(float(last["close"]) - float(prev["close"]))
        company.day_change_pct = _num(((float(last["close"]) - float(prev["close"])) / max(float(prev["close"]), 1e-6)) * 100.0)
        company.open_price = _num(last["open"])
        company.day_high = _num(last["high"])
        company.day_low = _num(last["low"])
        company.volume = _num(last["volume"], 1.0, 0)
        company.avg_volume = _num(hist["volume"].tail(20).mean(), 1.0, 0)
        tail_252 = hist.tail(252)
        company.week_52_high = _num(tail_252["high"].max())
        company.week_52_low = _num(tail_252["low"].min())

        # Compute & persist indicators for last 260 days
        ind_df = compute_indicators_df(hist[["date", "open", "high", "low", "close", "volume"]].copy())
        existing_ind_dates = {
            r[0] for r in db.query(StockIndicator.date).filter(StockIndicator.company_id == company.id).all()
        }
        new_inds = []
        for _, row in ind_df.tail(260).iterrows():
            dt = row["date"]
            if dt in existing_ind_dates:
                continue
            new_inds.append(StockIndicator(
                company_id=company.id,
                symbol=symbol,
                date=dt,
                rsi_14=_num(row.get("rsi_14")),
                macd=_num(row.get("macd"), 1.0, 3),
                macd_signal=_num(row.get("macd_signal"), 1.0, 3),
                macd_hist=_num(row.get("macd_hist"), 1.0, 3),
                sma_20=_num(row.get("sma_20")),
                sma_50=_num(row.get("sma_50")),
                sma_200=_num(row.get("sma_200")),
                ema_12=_num(row.get("ema_12")),
                ema_26=_num(row.get("ema_26")),
                bb_upper=_num(row.get("bb_upper")),
                bb_middle=_num(row.get("bb_middle")),
                bb_lower=_num(row.get("bb_lower")),
                volatility_20d=_num(row.get("volatility_20d")),
            ))
        if new_inds:
            db.bulk_save_objects(new_inds)

        # Fundamental info & statements (skip for indices)
        if include_financials and not symbol.startswith("^"):
            try:
                info = tk.info or {}
                company.name = info.get("longName") or info.get("shortName") or company.name
                company.description = info.get("longBusinessSummary") or company.description
                company.website = info.get("website") or company.website
                company.employees = info.get("fullTimeEmployees") or company.employees
                company.market_cap = _num(info.get("marketCap"), 1.0, 0) or company.market_cap
                company.beta = _num(info.get("beta")) or company.beta
                div_y = info.get("dividendYield")
                if div_y is not None:
                    # yfinance v1 returns dividendYield already as a percentage (e.g. 0.13 = 0.13%, 4.8 = 4.8%)
                    company.dividend_yield = _num(div_y)
                company.pe_ratio = _num(info.get("trailingPE")) or company.pe_ratio
                company.forward_pe = _num(info.get("forwardPE")) or company.forward_pe
                company.pb_ratio = _num(info.get("priceToBook")) or company.pb_ratio
                company.ps_ratio = _num(info.get("priceToSalesTrailing12Months")) or company.ps_ratio
                company.eps = _num(info.get("trailingEps")) or company.eps
                roe_val = info.get("returnOnEquity")
                if roe_val is not None:
                    company.roe = _num(roe_val * 100 if abs(roe_val) < 2.5 else roe_val)
                dte_val = info.get("debtToEquity")
                if dte_val is not None:
                    # yfinance gives debtToEquity in % (e.g. 42.5 -> 0.425x)
                    company.debt_to_equity = _num(dte_val / 100.0 if dte_val > 5 else dte_val)
                rev_g = info.get("revenueGrowth")
                if rev_g is not None:
                    company.revenue_growth = _num(rev_g * 100 if abs(rev_g) < 5 else rev_g)
                earn_g = info.get("earningsGrowth")
                if earn_g is not None:
                    company.earnings_growth = _num(earn_g * 100 if abs(earn_g) < 5 else earn_g)
                npm = info.get("profitMargins")
                if npm is not None:
                    company.net_profit_margin = _num(npm * 100 if abs(npm) < 2 else npm)
                opm = info.get("operatingMargins")
                if opm is not None:
                    company.operating_margin = _num(opm * 100 if abs(opm) < 2 else opm)
                company.current_ratio = _num(info.get("currentRatio")) or company.current_ratio
                company.ev_to_ebitda = _num(info.get("enterpriseToEbitda")) or company.ev_to_ebitda
                company.free_cash_flow = _num(info.get("freeCashflow"), 1.0, 0) or company.free_cash_flow
                company.total_revenue = _num(info.get("totalRevenue"), 1.0, 0) or company.total_revenue
                company.net_income = _num(info.get("netIncomeToCommon"), 1.0, 0) or company.net_income
                company.total_debt = _num(info.get("totalDebt"), 1.0, 0) or company.total_debt
                company.total_cash = _num(info.get("totalCash"), 1.0, 0) or company.total_cash

                # Compute ROCE approximation from ROA / operating income & capital employed if available
                roa_val = info.get("returnOnAssets")
                if roa_val is not None and company.roce is None:
                    company.roce = _num((roa_val * 100) * 1.45)
                elif company.roe is not None and company.debt_to_equity is not None:
                    company.roce = _num(company.roe / (1.0 + max(0.0, company.debt_to_equity) * 0.45))

                # Sync annual & quarterly financial statements
                _sync_statements(db, company, tk.financials, tk.balance_sheet, tk.cashflow, "annual")
                _sync_statements(db, company, tk.quarterly_financials, tk.quarterly_balance_sheet, tk.quarterly_cashflow, "quarterly")
            except Exception:
                pass

        company.data_source = "Yahoo Finance (yfinance)"
        company.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(company)
    except Exception as exc:
        db.rollback()
        print(f"[market_data] Error syncing {symbol}: {exc}")
    return company


def _sync_statements(db: Session, company: Company, fin_df, bs_df, cf_df, period_type: str):
    if fin_df is None or fin_df.empty:
        return
    cols = list(fin_df.columns)[:6]
    for col in cols:
        try:
            period_end = pd.to_datetime(col).date()
        except Exception:
            continue
        existing = (
            db.query(FinancialStatement)
            .filter(
                FinancialStatement.company_id == company.id,
                FinancialStatement.period_type == period_type,
                FinancialStatement.period_end == period_end,
            )
            .first()
        )
        if not existing:
            existing = FinancialStatement(
                company_id=company.id,
                symbol=company.symbol,
                period_type=period_type,
                period_end=period_end,
            )
            db.add(existing)
        existing.revenue = _pick_row(fin_df, col, ["Total Revenue", "Operating Revenue"])
        existing.operating_income = _pick_row(fin_df, col, ["Operating Income", "EBIT"])
        existing.ebitda = _pick_row(fin_df, col, ["EBITDA", "Normalized EBITDA"])
        existing.net_income = _pick_row(fin_df, col, ["Net Income", "Net Income Common Stockholders"])
        existing.eps = _pick_row(fin_df, col, ["Diluted EPS", "Basic EPS"])
        if bs_df is not None and not bs_df.empty and col in bs_df.columns:
            existing.total_assets = _pick_row(bs_df, col, ["Total Assets"])
            existing.total_liabilities = _pick_row(bs_df, col, ["Total Liabilities Net Minority Interest", "Total Debt"])
            existing.total_equity = _pick_row(bs_df, col, ["Stockholders Equity", "Total Equity Gross Minority Interest"])
            existing.total_debt = _pick_row(bs_df, col, ["Total Debt", "Long Term Debt"])
            existing.cash_and_equivalents = _pick_row(bs_df, col, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"])
        if cf_df is not None and not cf_df.empty and col in cf_df.columns:
            existing.operating_cash_flow = _pick_row(cf_df, col, ["Operating Cash Flow"])
            existing.free_cash_flow = _pick_row(cf_df, col, ["Free Cash Flow"])


def get_prices_df(db: Session, symbol: str, period: str = "1y") -> pd.DataFrame:
    company = db.query(Company).filter(Company.symbol == symbol).first()
    if not company:
        return pd.DataFrame()
    days_map = {
        "1d": 5, "5d": 10, "1w": 10, "1m": 32, "3m": 95,
        "6m": 186, "1y": 366, "3y": 1100, "5y": 1830, "all": 5000,
    }
    days = days_map.get(period.lower(), 366)
    cutoff = date.today() - timedelta(days=days)
    rows = (
        db.query(StockPrice)
        .filter(StockPrice.company_id == company.id, StockPrice.date >= cutoff)
        .order_by(StockPrice.date.asc())
        .all()
    )
    if not rows:
        rows = (
            db.query(StockPrice)
            .filter(StockPrice.company_id == company.id)
            .order_by(StockPrice.date.asc())
            .all()
        )
    if not rows:
        return pd.DataFrame()
    data = [{
        "date": r.date,
        "open": r.open,
        "high": r.high,
        "low": r.low,
        "close": r.close,
        "adj_close": r.adj_close if r.adj_close is not None else r.close,
        "volume": r.volume,
    } for r in rows]
    return pd.DataFrame(data)


def get_intraday_or_history(db: Session, symbol: str, period: str = "1y") -> List[Dict[str, Any]]:
    p = period.lower()
    if p == "1d":
        try:
            tk = yf.Ticker(symbol)
            h = tk.history(period="1d", interval="5m")
            if h is not None and not h.empty:
                h = h.reset_index()
                ts_col = h.columns[0]
                out = []
                for _, r in h.iterrows():
                    if pd.isna(r["Close"]):
                        continue
                    out.append({
                        "time": int(pd.to_datetime(r[ts_col]).timestamp()),
                        "date": str(r[ts_col]),
                        "open": round(float(r["Open"]), 2),
                        "high": round(float(r["High"]), 2),
                        "low": round(float(r["Low"]), 2),
                        "close": round(float(r["Close"]), 2),
                        "volume": int(r["Volume"] if pd.notna(r["Volume"]) else 0),
                    })
                if out:
                    return out
        except Exception:
            pass
    df = get_prices_df(db, symbol, p)
    if df.empty:
        return []
    out = []
    for _, r in df.iterrows():
        out.append({
            "time": r["date"].isoformat(),
            "date": r["date"].isoformat(),
            "open": round(float(r["open"]), 2),
            "high": round(float(r["high"]), 2),
            "low": round(float(r["low"]), 2),
            "close": round(float(r["close"]), 2),
            "volume": int(r["volume"] if pd.notna(r["volume"]) else 0),
        })
    return out


def ensure_company(db: Session, raw_symbol: str) -> Optional[Company]:
    symbol = normalize_symbol(raw_symbol)
    company = db.query(Company).filter(Company.symbol == symbol).first()
    if company and company.last_price is not None:
        return company
    meta = next((c for c in DEFAULT_STOCK_UNIVERSE if c["symbol"] == symbol), None)
    if not meta:
        idx = next((i for i in INDICES if i["symbol"] == symbol), None)
        if idx:
            meta = {"symbol": idx["symbol"], "short": idx["short"], "name": idx["name"], "sector": "Index", "industry": "Market Index", "exchange": "NSE/BSE"}
        else:
            meta = {"symbol": symbol, "short": symbol.replace(".NS", "").replace(".BO", ""), "name": symbol.replace(".NS", ""), "sector": "Diversified", "industry": "Equity", "exchange": "NSE"}
    return sync_company_from_yfinance(db, meta, period="2y", include_financials=not symbol.startswith("^"))


def serialize_company(c: Company) -> Dict[str, Any]:
    return {
        "symbol": c.symbol,
        "short_symbol": c.short_symbol,
        "name": c.name,
        "sector": c.sector,
        "industry": c.industry,
        "exchange": c.exchange,
        "currency": c.currency,
        "description": c.description,
        "website": c.website,
        "employees": c.employees,
        "last_price": c.last_price,
        "prev_close": c.prev_close,
        "day_change": c.day_change,
        "day_change_pct": c.day_change_pct,
        "open_price": c.open_price,
        "day_high": c.day_high,
        "day_low": c.day_low,
        "volume": c.volume,
        "avg_volume": c.avg_volume,
        "market_cap": c.market_cap,
        "week_52_high": c.week_52_high,
        "week_52_low": c.week_52_low,
        "beta": c.beta,
        "dividend_yield": c.dividend_yield,
        "pe_ratio": c.pe_ratio,
        "forward_pe": c.forward_pe,
        "pb_ratio": c.pb_ratio,
        "ps_ratio": c.ps_ratio,
        "eps": c.eps,
        "roe": c.roe,
        "roce": c.roce,
        "debt_to_equity": c.debt_to_equity,
        "revenue_growth": c.revenue_growth,
        "earnings_growth": c.earnings_growth,
        "net_profit_margin": c.net_profit_margin,
        "operating_margin": c.operating_margin,
        "current_ratio": c.current_ratio,
        "ev_to_ebitda": c.ev_to_ebitda,
        "free_cash_flow": c.free_cash_flow,
        "total_revenue": c.total_revenue,
        "net_income": c.net_income,
        "data_source": c.data_source,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }
