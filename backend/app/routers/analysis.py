from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ScreenerRequest
from app.services.market_data import ensure_company, get_prices_df
from app.services.fundamentals import compute_fundamental_analysis
from app.services.indicators import analyze_technicals
from app.services.anomaly import detect_anomalies
from app.services.screener import run_nl_screener

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


@router.get("/fundamentals/{symbol}")
def get_fundamentals(symbol: str, db: Session = Depends(get_db)):
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    return compute_fundamental_analysis(db, c)


@router.get("/technicals/{symbol}")
def get_technicals(symbol: str, period: str = "1y", db: Session = Depends(get_db)):
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    df = get_prices_df(db, c.symbol, period if period in ("6m", "1y", "3y", "5y") else "1y")
    return analyze_technicals(df)


@router.get("/anomalies/{symbol}")
def get_anomalies(symbol: str, lookback: int = 180, db: Session = Depends(get_db)):
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    df = get_prices_df(db, c.symbol, "2y")
    res = detect_anomalies(df, lookback=lookback)
    res["symbol"] = c.symbol
    res["name"] = c.name
    return res


@router.get("/full/{symbol}")
def get_full_analysis(symbol: str, db: Session = Depends(get_db)):
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    df = get_prices_df(db, c.symbol, "2y")
    return {
        "fundamentals": compute_fundamental_analysis(db, c),
        "technicals": analyze_technicals(df),
        "anomalies": detect_anomalies(df, lookback=180),
    }


@router.post("/screener")
def nl_screener(payload: ScreenerRequest, db: Session = Depends(get_db)):
    return run_nl_screener(db, payload.query)
