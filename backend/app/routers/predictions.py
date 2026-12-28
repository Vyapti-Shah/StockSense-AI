from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import PredictRequest
from app.services.market_data import ensure_company, get_prices_df
from app.services.ml_engine import train_and_forecast

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.get("/{symbol}")
def get_prediction(symbol: str, horizon: int = 5, retrain: bool = False, db: Session = Depends(get_db)):
    horizon = max(1, min(30, horizon))
    c = ensure_company(db, symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Stock not found")
    df = get_prices_df(db, c.symbol, "5y")
    res = train_and_forecast(c.symbol, df, horizon_days=horizon, force_retrain=retrain)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    res["company_name"] = c.name
    res["short_symbol"] = c.short_symbol
    return res


@router.post("/run")
def run_prediction(payload: PredictRequest, db: Session = Depends(get_db)):
    c = ensure_company(db, payload.symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Stock not found")
    df = get_prices_df(db, c.symbol, "5y")
    res = train_and_forecast(c.symbol, df, horizon_days=payload.horizon_days, force_retrain=payload.force_retrain)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    res["company_name"] = c.name
    res["short_symbol"] = c.short_symbol
    return res
