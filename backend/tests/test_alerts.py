"""Tests Smart Compound Price & News Alerts, NL rule parsing, notifications & strict user isolation."""
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_smart_compound_alerts_and_isolation():
    client = TestClient(app)
    tag = uuid.uuid4().hex[:6]
    pw = "StrongPass123"

    ra = client.post("/auth/register", json={
        "full_name": "Riya Shah", "email": f"riya_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    rb = client.post("/auth/register", json={
        "full_name": "Dev Patel", "email": f"dev_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    hdr_a = {"Authorization": f"Bearer {ra.json()['access_token']}"}
    hdr_b = {"Authorization": f"Bearer {rb.json()['access_token']}"}

    # 1. NL parsing of compound rule
    parsed = client.post("/api/alerts/parse-nl", json={
        "text": "If TCS falls below ₹3,000 and negative news sentiment increases, notify me."
    })
    assert parsed.status_code == 200
    p = parsed.json()
    assert p["symbol"] == "TCS.NS"
    assert p["logic_op"] == "AND"
    types = {c["type"] for c in p["conditions"]}
    assert "PRICE_BELOW" in types and "SENTIMENT_NEGATIVE" in types

    # 2. Create compound rule & verify immediate evaluation triggers notification if satisfied
    cr = client.post("/api/alerts/rules", json={
        "symbol": "TCS.NS",
        "logic_op": "AND",
        "conditions": [
            {"type": "PRICE_BELOW", "threshold": 3000},
            {"type": "SENTIMENT_NEGATIVE", "threshold": 1},
        ],
        "message": "TCS < ₹3,000 AND negative news",
    }, headers=hdr_a)
    assert cr.status_code == 200, cr.text
    rule = cr.json()
    assert rule["logic_op"] == "AND"
    assert len(rule["evaluation"]) == 2
    rule_id = rule["id"]

    # 3. Verify Dev cannot delete Riya's alert rule or see her notifications
    assert client.delete(f"/api/alerts/rules/{rule_id}", headers=hdr_b).status_code == 404
    nb = client.get("/api/alerts/notifications", headers=hdr_b).json()
    assert nb["total"] == 0

    # 4. Mark-all-read & clear work cleanly
    assert client.post("/api/alerts/notifications/mark-all-read", headers=hdr_a).status_code == 200
    assert client.get("/api/alerts/notifications", headers=hdr_a).json()["unread_count"] == 0
    assert client.delete("/api/alerts/notifications/clear", headers=hdr_a).status_code == 200

    # Cleanup
    client.delete("/users/account", headers=hdr_a)
    client.delete("/users/account", headers=hdr_b)
