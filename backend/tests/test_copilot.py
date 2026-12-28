"""Tests all 5 AI Stock Research Copilot intents + Document Intelligence upload & strict user isolation."""
import io
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_copilot_all_intents_and_doc_rag_isolation():
    client = TestClient(app)
    tag = uuid.uuid4().hex[:6]
    pw = "StrongPass123"

    ra = client.post("/auth/register", json={
        "full_name": "Kiran Mehta", "email": f"kiran_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    rb = client.post("/auth/register", json={
        "full_name": "Neha Joshi", "email": f"neha_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    hdr_a = {"Authorization": f"Bearer {ra.json()['access_token']}"}
    hdr_b = {"Authorization": f"Bearer {rb.json()['access_token']}"}

    # Seed Kiran's watchlist & portfolio
    client.post("/api/user/watchlist", json={"symbol": "RELIANCE.NS"}, headers=hdr_a)
    client.post("/api/user/watchlist", json={"symbol": "TCS.NS"}, headers=hdr_a)
    client.post("/users/trade", json={"symbol": "TCS.NS", "tx_type": "BUY", "quantity": 5}, headers=hdr_a)

    # 1. Strong IT companies
    r1 = client.post("/api/copilot/ask", json={"message": "Find five fundamentally strong IT companies."}, headers=hdr_a)
    assert r1.status_code == 200 and r1.json()["tables"]

    # 2. Portfolio vs NIFTY 50
    r2 = client.post("/api/copilot/ask", json={"message": "Compare my portfolio with NIFTY 50."}, headers=hdr_a)
    assert r2.status_code == 200 and r2.json()["intent"] == "portfolio_vs_nifty"

    # 3. Watchlist unusual trading volume
    r3 = client.post("/api/copilot/ask", json={"message": "Which stocks in my watchlist have unusual trading volume?"}, headers=hdr_a)
    assert r3.status_code == 200 and r3.json()["intent"] == "watchlist_anomalies"

    # 4. Explain why stock fallen recently
    r4 = client.post("/api/copilot/ask", json={"message": "Explain why RELIANCE has fallen recently.", "active_symbol": "RELIANCE.NS"}, headers=hdr_a)
    assert r4.status_code == 200 and r4.json()["intent"] == "explain_decline"

    # 5. Generate detailed PDF report
    r5 = client.post("/api/copilot/ask", json={"message": "Generate a detailed report on TCS.", "active_symbol": "TCS.NS"}, headers=hdr_a)
    assert r5.status_code == 200 and r5.json()["actions"]

    # 6. Upload private quarterly financial report & query it via RAG
    sample_doc = (
        "TCS Q4 FY26 Earnings Highlights. Total revenue reached ₹64,479 crore, up 5.3% year-on-year. "
        "Net profit after tax stood at ₹12,224 crore with operating margin of 24.6%. "
        "Free cash flow remained strong at ₹11,800 crore. Management guidance expects accelerating AI deal pipeline next fiscal."
    ).encode("utf-8")
    up = client.post(
        "/api/copilot/documents/upload",
        data={"symbol": "TCS.NS", "title": "TCS Q4 FY26 Highlights", "doc_type": "quarterly_report", "period": "Q4 FY26"},
        files={"file": ("tcs_q4.txt", io.BytesIO(sample_doc), "text/plain")},
        headers=hdr_a,
    )
    assert up.status_code == 200, up.text
    doc_id = up.json()["id"]

    qa = client.post("/api/copilot/ask", json={"message": "Extract financial metrics and guidance from this report", "doc_id": doc_id}, headers=hdr_a)
    assert qa.status_code == 200 and qa.json()["intent"] == "document_qa"
    assert qa.json()["tables"]

    # Verify Neha CANNOT read or delete Kiran's private document
    assert client.get(f"/api/copilot/documents/{doc_id}", headers=hdr_b).status_code == 403
    assert client.delete(f"/api/copilot/documents/{doc_id}", headers=hdr_b).status_code == 403

    # Cleanup
    client.delete(f"/api/copilot/documents/{doc_id}", headers=hdr_a)
    client.delete("/users/account", headers=hdr_a)
    client.delete("/users/account", headers=hdr_b)
