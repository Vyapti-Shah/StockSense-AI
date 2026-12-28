"""Tests the 3-Agent AI Bullish vs Bearish Debate Room (LangGraph pipeline, RAG citations & Claim Audit)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_ai_debate_room_tcs():
    client = TestClient(app)
    r = client.post("/api/debate/run", json={"symbol": "TCS.NS", "custom_focus": "AI growth vs IT spend slowdown", "rounds": 2})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["short_symbol"] == "TCS"
    assert len(d["bull_agent"]["claims"]) >= 3
    assert len(d["bear_agent"]["claims"]) >= 3
    assert len(d["rebuttals"]) == 2
    assert len(d["judge_agent"]["audit_table"]) >= 4
    assert len(d["graph_trace"]) == 6
    assert d["judge_agent"]["verdict"]
    assert d["id"] > 0

    # History endpoint returns saved debate
    h = client.get("/api/debate/history")
    assert h.status_code == 200
    assert any(x["id"] == d["id"] for x in h.json())
