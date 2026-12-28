import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, ChatConversation
from app.auth import get_optional_user
from app.schemas import ChatRequest, DocumentIngestRequest
from app.services.ai_agent import run_financial_agent
from app.services.rag_store import upsert_document, collection_stats, search_documents
from app.services.market_data import normalize_symbol

router = APIRouter(prefix="/api/agent", tags=["AI Agent & RAG"])


@router.post("/chat")
def chat_with_agent(
    payload: ChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    result = run_financial_agent(db, payload.message, active_symbol=payload.symbol)
    if user:
        conv = None
        if payload.conversation_id:
            conv = db.query(ChatConversation).filter(
                ChatConversation.id == payload.conversation_id,
                ChatConversation.user_id == user.id,
            ).first()
        if not conv:
            conv = ChatConversation(
                user_id=user.id,
                symbol=result.get("symbol") or payload.symbol,
                title=payload.message.strip()[:80],
                messages_json="[]",
            )
            db.add(conv)
            db.flush()
        try:
            msgs = json.loads(conv.messages_json or "[]")
        except Exception:
            msgs = []
        msgs.append({"role": "user", "content": payload.message, "at": datetime.utcnow().isoformat()})
        msgs.append({"role": "assistant", "content": result.get("reply", ""), "tool_trace": result.get("tool_trace", []), "at": datetime.utcnow().isoformat()})
        conv.messages_json = json.dumps(msgs[-40:])
        conv.updated_at = datetime.utcnow()
        db.commit()
        result["conversation_id"] = conv.id
    return result


@router.get("/rag/stats")
def rag_stats():
    return collection_stats()


@router.get("/rag/search")
def rag_search(q: str, symbol: str = "", limit: int = 5):
    sym = normalize_symbol(symbol) if symbol else None
    return {"query": q, "results": search_documents(q, symbol=sym, limit=limit)}


@router.post("/rag/ingest")
def rag_ingest(payload: DocumentIngestRequest):
    sym = normalize_symbol(payload.symbol)
    chunks = upsert_document(
        symbol=sym,
        title=payload.title,
        content=payload.content,
        doc_type=payload.doc_type,
        period=payload.period,
        source=payload.source,
    )
    return {"symbol": sym, "title": payload.title, "chunks_indexed": chunks, "stats": collection_stats()}
