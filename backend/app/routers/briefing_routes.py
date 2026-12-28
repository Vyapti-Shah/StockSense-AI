"""Personalized Daily Market Briefing API routes (strictly isolated by verified user_id)."""
import json
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, DailyBriefing
from app.auth import get_current_user
from app.services.briefing import (
    generate_user_briefing, serialize_briefing, send_briefing_email, render_briefing_email_html,
)

router = APIRouter(prefix="/api/briefing", tags=["Personalized Daily Briefing"])


class BriefingPrefsRequest(BaseModel):
    daily_email_enabled: bool = True
    briefing_time: str = "08:30"


@router.get("/today")
def get_today_briefing(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = generate_user_briefing(db, user, force=False)
    try:
        prefs = json.loads(user.preferences_json or "{}")
    except Exception:
        prefs = {}
    data["schedule"] = {
        "daily_email_enabled": prefs.get("daily_email_enabled", True),
        "briefing_time": prefs.get("briefing_time", "08:30"),
        "timezone": "IST (UTC+5:30)",
    }
    return data


@router.post("/generate")
def regenerate_briefing(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = generate_user_briefing(db, user, force=True)
    return data


@router.get("/history")
def list_briefings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == user.id)
        .order_by(DailyBriefing.brief_date.desc())
        .limit(14)
        .all()
    )
    return [serialize_briefing(r) for r in rows]


@router.post("/send-email")
def email_today_briefing(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today_data = generate_user_briefing(db, user, force=False)
    rec = db.query(DailyBriefing).filter(
        DailyBriefing.id == today_data["id"],
        DailyBriefing.user_id == user.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Briefing not found.")
    return send_briefing_email(db, rec, user)


@router.get("/email-preview/{briefing_id}", response_class=HTMLResponse)
def preview_email_html(briefing_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = db.query(DailyBriefing).filter(
        DailyBriefing.id == briefing_id,
        DailyBriefing.user_id == user.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Briefing not found.")
    return HTMLResponse(content=render_briefing_email_html(rec, user))


@router.put("/preferences")
def update_briefing_preferences(
    payload: BriefingPrefsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        prefs = json.loads(user.preferences_json or "{}")
    except Exception:
        prefs = {}
    prefs["daily_email_enabled"] = payload.daily_email_enabled
    prefs["briefing_time"] = payload.briefing_time
    user.preferences_json = json.dumps(prefs)
    user.updated_at = datetime.utcnow()
    db.commit()
    return {
        "status": "saved",
        "schedule": {
            "daily_email_enabled": payload.daily_email_enabled,
            "briefing_time": payload.briefing_time,
            "timezone": "IST (UTC+5:30)",
        },
    }
