"""AI Stock Research Copilot & Personalized Document Intelligence Endpoints."""
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.config import DATA_DIR
from app.database import get_db
from app.models import User, UploadedDocument
from app.auth import get_optional_user
from app.services.market_data import normalize_symbol
from app.services.rag_store import upsert_document
from app.services.copilot_engine import extract_text_from_upload, run_copilot

router = APIRouter(prefix="/api/copilot", tags=["AI Stock Research Copilot"])

DOCS_DIR = DATA_DIR / "uploaded_docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


class CopilotChatRequest(BaseModel):
    message: str = Field(..., min_length=2)
    active_symbol: Optional[str] = "RELIANCE.NS"
    selected_symbols: Optional[List[str]] = None
    doc_id: Optional[int] = None


@router.post("/ask")
def ask_copilot(
    payload: CopilotChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return run_copilot(
        db=db,
        message=payload.message,
        user=user,
        active_symbol=payload.active_symbol,
        selected_symbols=payload.selected_symbols,
        doc_id=payload.doc_id,
    )


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    symbol: str = Form("TCS.NS"),
    title: str = Form(""),
    doc_type: str = Form("annual_report"),
    period: str = Form("FY2026"),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "report.txt"
    if not any(filename.lower().endswith(ext) for ext in (".pdf", ".txt", ".md", ".csv")):
        raise HTTPException(status_code=400, detail="Supported formats: PDF, TXT, MD, CSV.")
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10 MB).")

    text = extract_text_from_upload(filename, raw).strip()
    if len(text) < 20:
        raise HTTPException(status_code=400, detail="Could not extract readable text from this file.")

    sym = normalize_symbol(symbol)
    doc_title = title.strip() or Path(filename).stem.replace("_", " ").replace("-", " ")

    # Persist file safely inside d:\Stock_researcher\data\uploaded_docs
    safe_name = f"{user.id if user else 'pub'}_{int(datetime.utcnow().timestamp())}_{Path(filename).name}"
    saved_path = DOCS_DIR / safe_name
    saved_path.write_bytes(raw)

    doc = UploadedDocument(
        user_id=user.id if user else None,
        symbol=sym,
        title=doc_title,
        filename=filename,
        doc_type=doc_type,
        period=period,
        text_content=text[:150_000],
        char_count=len(text),
        file_path=str(saved_path),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    chunks = upsert_document(
        symbol=sym,
        title=doc_title,
        content=text[:120_000],
        doc_type=doc_type,
        period=period,
        source=f"Uploaded: {filename}",
        user_id=user.id if user else None,
        doc_id=doc.id,
    )
    doc.chunk_count = chunks
    db.commit()

    return {
        "id": doc.id,
        "symbol": doc.symbol,
        "title": doc.title,
        "filename": doc.filename,
        "doc_type": doc.doc_type,
        "period": doc.period,
        "char_count": doc.char_count,
        "chunk_count": doc.chunk_count,
        "uploaded_at": doc.uploaded_at.isoformat(),
    }


@router.get("/documents")
def list_documents(
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(UploadedDocument)
    if user:
        q = q.filter((UploadedDocument.user_id == user.id) | (UploadedDocument.user_id.is_(None)))
    else:
        q = q.filter(UploadedDocument.user_id.is_(None))
    rows = q.order_by(UploadedDocument.uploaded_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "short_symbol": (r.symbol or "").replace(".NS", ""),
            "title": r.title,
            "filename": r.filename,
            "doc_type": r.doc_type,
            "period": r.period,
            "char_count": r.char_count,
            "chunk_count": r.chunk_count,
            "is_private": r.user_id is not None,
            "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None,
        }
        for r in rows
    ]


@router.get("/documents/{doc_id}")
def get_document(
    doc_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    doc = db.query(UploadedDocument).filter(UploadedDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.user_id is not None and (not user or doc.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    return {
        "id": doc.id,
        "symbol": doc.symbol,
        "title": doc.title,
        "filename": doc.filename,
        "doc_type": doc.doc_type,
        "period": doc.period,
        "char_count": doc.char_count,
        "chunk_count": doc.chunk_count,
        "text_content": doc.text_content[:20_000],
        "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
    }


@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    doc = db.query(UploadedDocument).filter(UploadedDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.user_id is not None and (not user or doc.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    if doc.file_path and Path(doc.file_path).exists():
        try:
            Path(doc.file_path).unlink()
        except Exception:
            pass
    db.delete(doc)
    db.commit()
    return {"status": "deleted", "id": doc_id}
