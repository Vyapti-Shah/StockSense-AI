"""Smart Price, Technical & News Alert APIs (strictly scoped by verified user_id)."""
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, PriceAlert, AlertNotification
from app.auth import get_current_user
from app.services.market_data import normalize_symbol, ensure_company
from app.services.alert_engine import parse_nl_alert, evaluate_alert_rule, scan_all_user_alerts

router = APIRouter(prefix="/api/alerts", tags=["Smart Price & News Alerts"])


class ConditionSpec(BaseModel):
    type: str
    threshold: float = 0.0


class SmartAlertCreateRequest(BaseModel):
    symbol: str
    logic_op: str = "AND"
    conditions: List[ConditionSpec] = Field(..., min_length=1, max_length=5)
    message: Optional[str] = ""


class ParseAlertRequest(BaseModel):
    text: str = Field(..., min_length=4)
    default_symbol: Optional[str] = "TCS.NS"


@router.post("/parse-nl")
def parse_natural_language_alert(payload: ParseAlertRequest):
    return parse_nl_alert(payload.text, payload.default_symbol or "TCS.NS")


@router.get("/rules")
def list_alert_rules(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rules = (
        db.query(PriceAlert)
        .filter(PriceAlert.user_id == user.id)
        .order_by(PriceAlert.created_at.desc())
        .all()
    )
    return [evaluate_alert_rule(db, r, create_notification=False) for r in rules]


@router.post("/rules")
def create_smart_alert(
    payload: SmartAlertCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sym = normalize_symbol(payload.symbol)
    ensure_company(db, sym)
    conds = [{"type": c.type.upper(), "threshold": float(c.threshold)} for c in payload.conditions]
    alert_type = conds[0]["type"] if len(conds) == 1 else "COMPOUND"
    logic = "OR" if payload.logic_op.upper() == "OR" else "AND"
    msg = (payload.message or "").strip() or (
        f" {logic} ".join(f"{c['type']} {c['threshold']}" for c in conds)
    )

    alert = PriceAlert(
        user_id=user.id,
        symbol=sym,
        alert_type=alert_type,
        threshold=conds[0]["threshold"],
        logic_op=logic,
        conditions_json=json.dumps(conds),
        message=msg[:250],
        is_active=True,
        triggered=False,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return evaluate_alert_rule(db, alert, create_notification=True)


@router.post("/scan")
def run_alert_scan(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return scan_all_user_alerts(db, user_id=user.id)


@router.delete("/rules/{alert_id}")
def delete_alert_rule(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Alert rule not found.")
    db.delete(row)
    db.commit()
    return {"status": "deleted", "id": alert_id}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AlertNotification)
        .filter(AlertNotification.user_id == user.id)
        .order_by(AlertNotification.triggered_at.desc())
        .limit(40)
        .all()
    )
    unread = sum(1 for r in rows if not r.is_read)
    return {
        "unread_count": unread,
        "total": len(rows),
        "items": [
            {
                "id": r.id,
                "symbol": r.symbol,
                "short_symbol": r.symbol.replace(".NS", ""),
                "title": r.title,
                "summary": r.summary,
                "metric_badge": r.metric_badge,
                "severity": r.severity,
                "is_read": bool(r.is_read),
                "triggered_at": r.triggered_at.isoformat() if r.triggered_at else None,
            }
            for r in rows
        ],
    }


@router.post("/notifications/mark-all-read")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(AlertNotification).filter(
        AlertNotification.user_id == user.id,
        AlertNotification.is_read == False,
    ).update({"is_read": True})
    db.commit()
    return {"status": "all_read"}


@router.delete("/notifications/clear")
def clear_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(AlertNotification).filter(AlertNotification.user_id == user.id).delete()
    db.commit()
    return {"status": "cleared"}
