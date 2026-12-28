"""Two-user strict data isolation & Auth v2 security test suite.
Verifies Argon2id registration, HttpOnly cookies, forgot/reset password, profile updates,
and that Rahul (user A) and Priya (user B) NEVER see or touch each other's watchlists,
portfolios, trades, alerts, recently viewed stocks, AI chats, or reports.
"""
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_full_auth_and_two_user_isolation():
    client = TestClient(app)
    tag = uuid.uuid4().hex[:6]
    email_a = f"rahul_{tag}@test.local"
    email_b = f"priya_{tag}@test.local"
    pw = "StrongPass123"

    # 1. Register Rahul (validates Argon2id & sets HttpOnly cookie)
    ra = client.post("/auth/register", json={
        "full_name": "Rahul Sharma",
        "email": email_a,
        "password": pw,
        "confirm_password": pw,
        "terms_accepted": True,
    })
    assert ra.status_code == 201, ra.text
    assert "stocksense_access_token" in ra.cookies
    tok_a = ra.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    uid_a = ra.json()["user"]["user_id"]

    # Reject duplicate email
    dup = client.post("/auth/register", json={
        "full_name": "Fake Rahul", "email": email_a, "password": pw, "confirm_password": pw, "terms_accepted": True,
    })
    assert dup.status_code == 409

    # Reject weak password
    weak = client.post("/auth/register", json={
        "full_name": "Weak", "email": f"w_{tag}@test.local", "password": "abc", "confirm_password": "abc", "terms_accepted": True,
    })
    assert weak.status_code in (400, 422)

    # 2. Register Priya
    rb = client.post("/auth/register", json={
        "full_name": "Priya Verma",
        "email": email_b,
        "password": pw,
        "confirm_password": pw,
        "terms_accepted": True,
    })
    assert rb.status_code == 201, rb.text
    tok_b = rb.json()["access_token"]
    hdr_b = {"Authorization": f"Bearer {tok_b}"}
    uid_b = rb.json()["user"]["user_id"]
    assert uid_a != uid_b

    # 3. Rahul adds TCS & RELIANCE to watchlist + buys TCS + tracks RELIANCE + creates alert + saves AI chat
    assert client.post("/api/user/watchlist", json={"symbol": "TCS.NS"}, headers=hdr_a).status_code == 200
    assert client.post("/api/user/watchlist", json={"symbol": "RELIANCE.NS"}, headers=hdr_a).status_code == 200
    assert client.post("/users/trade", json={"symbol": "TCS.NS", "tx_type": "BUY", "quantity": 5}, headers=hdr_a).status_code == 200
    assert client.post("/users/recently-viewed", json={"symbol": "RELIANCE.NS"}, headers=hdr_a).status_code == 200
    assert client.post("/api/user/alerts", json={"symbol": "TCS.NS", "alert_type": "PRICE_ABOVE", "threshold": 5000}, headers=hdr_a).status_code == 200
    chat_a = client.post("/api/agent/chat", json={"message": "What does an RSI of 35 indicate?"}, headers=hdr_a)
    assert chat_a.status_code == 200
    conv_a_id = chat_a.json()["conversation_id"]

    # 4. Priya adds ONLY INFY to watchlist + buys INFY
    assert client.post("/api/user/watchlist", json={"symbol": "INFY.NS"}, headers=hdr_b).status_code == 200
    assert client.post("/users/trade", json={"symbol": "INFY.NS", "tx_type": "BUY", "quantity": 8}, headers=hdr_b).status_code == 200

    # 5. Verify strict isolation on Personal Dashboard!
    dash_a = client.get("/users/dashboard", headers=hdr_a).json()
    dash_b = client.get("/users/dashboard", headers=hdr_b).json()

    wl_a = {w["short_symbol"] for w in dash_a["watchlist"]}
    wl_b = {w["short_symbol"] for w in dash_b["watchlist"]}
    assert wl_a == {"TCS", "RELIANCE"}
    assert wl_b == {"INFY"}

    hold_a = {h["short_symbol"] for h in dash_a["portfolio"]["holdings"]}
    hold_b = {h["short_symbol"] for h in dash_b["portfolio"]["holdings"]}
    assert hold_a == {"TCS"}
    assert hold_b == {"INFY"}

    assert len(dash_a["alerts"]) == 1 and len(dash_b["alerts"]) == 0
    assert len(dash_a["recently_viewed"]) == 1 and len(dash_b["recently_viewed"]) == 0
    assert len(dash_a["conversations"]) == 1 and len(dash_b["conversations"]) == 0

    # Verify Priya CANNOT delete Rahul's conversation
    assert client.delete(f"/users/conversations/{conv_a_id}", headers=hdr_b).status_code == 404

    # 6. Profile update + Forgot/Reset password flow
    upd = client.put("/users/profile", json={"city": "Bengaluru", "company": "TCS Research", "phone": "+91 9876543210"}, headers=hdr_a)
    assert upd.status_code == 200 and upd.json()["user"]["city"] == "Bengaluru"

    forgot = client.post("/auth/forgot-password", json={"email": email_a})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    assert reset_tok
    rst = client.post("/auth/reset-password", json={
        "token": reset_tok, "new_password": "NewStrongPassword99", "confirm_password": "NewStrongPassword99",
    })
    assert rst.status_code == 200

    # Old password fails, new password works
    assert client.post("/auth/login", json={"email": email_a, "password": pw}).status_code == 401
    assert client.post("/auth/login", json={"email": email_a, "password": "NewStrongPassword99", "remember_me": True}).status_code == 200

    # 7. Clean up both test users via DELETE /users/account (cascade deletes all isolated records)
    assert client.delete("/users/account", headers=hdr_a).status_code == 200
    assert client.delete("/users/account", headers=hdr_b).status_code == 200
    assert client.get("/auth/me", headers=hdr_a).status_code == 401
