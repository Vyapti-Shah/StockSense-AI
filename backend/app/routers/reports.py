import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ResearchReport, User
from app.auth import get_optional_user
from app.schemas import ReportRequest
from app.services.market_data import ensure_company
from app.services.pdf_report import build_research_report

router = APIRouter(prefix="/api/reports", tags=["Research Reports"])


@router.post("/generate")
def generate_report(
    payload: ReportRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    c = ensure_company(db, payload.symbol)
    if not c:
        raise HTTPException(status_code=404, detail="Company not found")
    data = build_research_report(db, c, include_ml=payload.include_ml)
    if user and data.get("id"):
        rec = db.query(ResearchReport).filter(ResearchReport.id == data["id"]).first()
        if rec:
            rec.user_id = user.id
            db.commit()
    return data


@router.get("")
def list_reports(
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(ResearchReport)
    if user:
        q = q.filter(ResearchReport.user_id == user.id)
    rows = q.order_by(ResearchReport.generated_at.desc()).limit(25).all()
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "title": r.title,
            "data_source": r.data_source,
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
            "pdf_url": f"/api/reports/{r.id}/pdf",
        }
        for r in rows
    ]


@router.get("/{report_id}")
def get_report(
    report_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    r = db.query(ResearchReport).filter(ResearchReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    if user and r.user_id is not None and r.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied to another user's report.")
    data = json.loads(r.content_json)
    data["id"] = r.id
    data["pdf_url"] = f"/api/reports/{r.id}/pdf"
    return data


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    r = db.query(ResearchReport).filter(ResearchReport.id == report_id).first()
    if not r or not r.pdf_path:
        raise HTTPException(status_code=404, detail="PDF not found")
    if user and r.user_id is not None and r.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied to another user's report.")
    p = Path(r.pdf_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="PDF file missing on disk")
    return FileResponse(
        path=str(p),
        media_type="application/pdf",
        filename=p.name,
    )
