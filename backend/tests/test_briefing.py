"""Tests Personalized Daily Market Briefing generation, two-user isolation,
email preview archival, and briefing schedule preferences.
"""
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_personalized_daily_briefing_and_isolation():
    client = TestClient(app)
    tag = uuid.uuid4().hex[:6]
    pw = "StrongPass123"

    ra = client.post("/auth/register", json={
        "full_name": "Maya Kapoor", "email": f"maya_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    rb = client.post("/auth/register", json={
        "full_name": "Arav Singh", "email": f"arav_{tag}@test.local",
        "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    assert ra.status_code == 201 and rb.status_code == 201
    hdr_a = {"Authorization": f"Bearer {ra.json()['access_token']}"}
    hdr_b = {"Authorization": f"Bearer {rb.json()['access_token']}"}

    # Maya holds TCS & RELIANCE; Arav holds ONLY HDFCBANK
    client.post("/users/trade", json={"symbol": "TCS.NS", "tx_type": "BUY", "quantity": 5}, headers=hdr_a)
    client.post("/api/user/watchlist", json={"symbol": "RELIANCE.NS"}, headers=hdr_a)
    client.post("/users/trade", json={"symbol": "HDFCBANK.NS", "tx_type": "BUY", "quantity": 10}, headers=hdr_b)

    ba = client.post("/api/briefing/generate", headers=hdr_a)
    bb = client.post("/api/briefing/generate", headers=hdr_b)
    assert ba.status_code == 200 and bb.status_code == 200

    da, db_ = ba.json(), bb.json()
    assert "Maya" in da["greeting"]
    assert "Arav" in db_["greeting"]
    assert da["id"] != db_["id"]
    assert len(da["highlights"]) >= 4
    assert len(da["priorities"]) >= 3
    assert len(da["market_summary"]) == 3

    # Email preview generated & strictly isolated
    em = client.post("/api/briefing/send-email", headers=hdr_a)
    assert em.status_code == 200
    assert "preview_url" in em.json()
    prev = client.get(em.json()["preview_url"], headers=hdr_a)
    assert prev.status_code == 200 and "Maya" in prev.text
    # Arav CANNOT read Maya's briefing email preview
    assert client.get(em.json()["preview_url"], headers=hdr_b).status_code == 404

    # Schedule preferences persist
    pr = client.put("/api/briefing/preferences", json={"daily_email_enabled": True, "briefing_time": "08:15"}, headers=hdr_a)
    assert pr.status_code == 200 and pr.json()["schedule"]["briefing_time"] == "08:15"

    # Cleanup
    client.delete("/users/account", headers=hdr_a)
    client.delete("/users/account", headers=hdr_b)
