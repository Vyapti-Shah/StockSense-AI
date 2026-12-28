r"""Persistent Qdrant Vector Store for Financial RAG (local embedded path inside d:\Stock_researcher\data\qdrant_storage).
Uses deterministic dense hashing/n-gram embeddings so RAG works instantaneously offline without huge model downloads.
"""
import atexit
import hashlib
import math
import re
import threading
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.config import QDRANT_DIR, QDRANT_URL

COLLECTION_NAME = "stocksense_financial_docs"
VECTOR_DIM = 256

_client: Optional[QdrantClient] = None
_qdrant_lock = threading.RLock()


def _close_qdrant():
    global _client
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
        _client = None


atexit.register(_close_qdrant)


def get_qdrant() -> QdrantClient:
    global _client
    if _client is not None:
        return _client
    if QDRANT_URL:
        _client = QdrantClient(url=QDRANT_URL)
    else:
        QDRANT_DIR.mkdir(parents=True, exist_ok=True)
        _client = QdrantClient(path=str(QDRANT_DIR))
    existing = [c.name for c in _client.get_collections().collections]
    if COLLECTION_NAME not in existing:
        _client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )
    return _client


def _embed_text(text: str) -> List[float]:
    """Deterministic L2-normalized signed feature-hashing embedding over unigrams & bigrams."""
    vec = [0.0] * VECTOR_DIM
    tokens = re.findall(r"[a-zA-Z0-9%]+", (text or "").lower())
    if not tokens:
        return vec
    grams = tokens + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for g in grams:
        h = hashlib.blake2b(g.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % VECTOR_DIM
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        weight = 1.3 if "_" in g else 1.0
        vec[idx] += sign * weight
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def chunk_text(text: str, chunk_size: int = 550, overlap: int = 80) -> List[str]:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if len(clean) <= chunk_size:
        return [clean] if clean else []
    chunks = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + chunk_size)
        if end < len(clean):
            space = clean.rfind(" ", start + 100, end)
            if space > start:
                end = space
        chunks.append(clean[start:end].strip())
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
    return [c for c in chunks if c]


def upsert_document(
    symbol: str,
    title: str,
    content: str,
    doc_type: str = "company_profile",
    period: str = "FY2026",
    source: str = "StockSense AI",
    user_id: Optional[int] = None,
    doc_id: Optional[int] = None,
) -> int:
    with _qdrant_lock:
        client = get_qdrant()
        chunks = chunk_text(content)
        if not chunks:
            return 0
        points = []
        for idx, chunk in enumerate(chunks):
            raw_id = f"{user_id or 'pub'}|{doc_id or ''}|{symbol}|{doc_type}|{title}|{idx}"
            pt_id = int(hashlib.md5(raw_id.encode("utf-8")).hexdigest()[:15], 16)
            payload = {
                "symbol": symbol.upper(),
                "title": title,
                "doc_type": doc_type,
                "period": period,
                "source": source,
                "chunk_index": idx,
                "text": chunk,
                "owner_scope": f"user_{user_id}" if user_id is not None else "public",
                "doc_id": doc_id if doc_id is not None else -1,
            }
            points.append(PointStruct(id=pt_id, vector=_embed_text(f"{title} {symbol} {chunk}"), payload=payload))
        client.upsert(collection_name=COLLECTION_NAME, points=points)
        return len(points)


def search_documents(
    query: str,
    symbol: Optional[str] = None,
    limit: int = 5,
    user_id: Optional[int] = None,
    doc_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    with _qdrant_lock:
        client = get_qdrant()
        qvec = _embed_text(query)
        must_conds = []
        if doc_id is not None:
            must_conds.append(FieldCondition(key="doc_id", match=MatchValue(value=doc_id)))
            if user_id is not None:
                must_conds.append(FieldCondition(key="owner_scope", match=MatchValue(value=f"user_{user_id}")))
            else:
                must_conds.append(FieldCondition(key="owner_scope", match=MatchValue(value="public")))
            qfilter = Filter(must=must_conds)
        else:
            # Exclude private user documents from general search (keeps pre-existing public points searchable too)
            if symbol:
                must_conds.append(FieldCondition(key="symbol", match=MatchValue(value=symbol.upper())))
            qfilter = Filter(must=must_conds) if must_conds else None
        try:
            res = client.query_points(
                collection_name=COLLECTION_NAME,
                query=qvec,
                query_filter=qfilter,
                limit=limit * 2,
                with_payload=True,
            )
            hits = [
                h for h in res.points
                if (doc_id is not None) or (h.payload.get("owner_scope", "public") == "public")
            ][:limit]
        except Exception:
            hits = []
        if not hits and symbol and doc_id is None:
            try:
                res = client.query_points(
                    collection_name=COLLECTION_NAME,
                    query=qvec,
                    limit=limit * 2,
                    with_payload=True,
                )
                hits = [h for h in res.points if h.payload.get("owner_scope", "public") == "public"][:limit]
            except Exception:
                hits = []
        return [{
            "score": round(float(h.score), 3),
            "symbol": h.payload.get("symbol"),
            "title": h.payload.get("title"),
            "doc_type": h.payload.get("doc_type"),
            "period": h.payload.get("period"),
            "source": h.payload.get("source"),
            "doc_id": h.payload.get("doc_id"),
            "text": h.payload.get("text"),
        } for h in hits]


def collection_stats() -> Dict[str, Any]:
    try:
        client = get_qdrant()
        info = client.get_collection(COLLECTION_NAME)
        return {
            "collection": COLLECTION_NAME,
            "vectors_count": getattr(info, "points_count", 0) or 0,
            "storage_mode": "external_server" if QDRANT_URL else "local_embedded",
            "path": str(QDRANT_DIR) if not QDRANT_URL else QDRANT_URL,
        }
    except Exception as exc:
        return {"collection": COLLECTION_NAME, "vectors_count": 0, "error": str(exc)}
