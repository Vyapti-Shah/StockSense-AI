"""API Routes for the AI Bullish vs Bearish Debate Room."""
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, DebateRecord
from app.auth import get_optional_user
from app.services.debate_engine import run_stock_debate

router = APIRouter(prefix="/api/debate", tags=["AI Debate Room"])


class DebateRequest(BaseModel):
    symbol: str = "TCS.NS"
    custom_focus: Optional[str] = ""
    rounds: int = Field(default=2, ge=1, le=2)


@router.post("/run")
def run_debate(
    payload: DebateRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    try:
        result = run_stock_debate(db, payload.symbol, custom_focus=payload.custom_focus or "", rounds=payload.rounds)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    rec = DebateRecord(
        user_id=user.id if user else None,
        symbol=result["symbol"],
        company_name=result["company_name"],
        verdict=result["judge_agent"]["verdict"],
        bull_score=result["bull_agent"]["score"],
        bear_score=result["bear_agent"]["score"],
        payload_json=json.dumps(result),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    result["id"] = rec.id
    return result


@router.get("/history")
def debate_history(
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(DebateRecord)
    if user:
        q = q.filter(DebateRecord.user_id == user.id)
    rows = q.order_by(DebateRecord.created_at.desc()).limit(15).all()
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "short_symbol": r.symbol.replace(".NS", ""),
            "company_name": r.company_name,
            "verdict": r.verdict,
            "bull_score": r.bull_score,
            "bear_score": r.bear_score,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/{debate_id}")
def get_debate_by_id(
    debate_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rec = db.query(DebateRecord).filter(DebateRecord.id == debate_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Debate not found.")
    if user and rec.user_id is not None and rec.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    data = json.loads(rec.payload_json)
    data["id"] = rec.id
    return data
