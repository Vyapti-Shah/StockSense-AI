"""Automated API, ML, RAG, and Report tests for StockSense AI."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_market_overview():
    r = client.get("/api/market/overview")
    assert r.status_code == 200
    data = r.json()
    assert len(data["indices"]) >= 1
    assert len(data["stocks"]) >= 5


def test_stock_detail_and_history():
    r = client.get("/api/market/stock/RELIANCE.NS")
    assert r.status_code == 200
    d = r.json()
    assert d["short_symbol"] == "RELIANCE"
    assert d["last_price"] > 0

    h = client.get("/api/market/history/RELIANCE.NS?period=6m")
    assert h.status_code == 200
    assert len(h.json()["candles"]) > 20


def test_full_analysis_and_screener():
    r = client.get("/api/analysis/full/TCS.NS")
    assert r.status_code == 200
    d = r.json()
    assert "fundamentals" in d and "technicals" in d and "anomalies" in d

    s = client.post("/api/analysis/screener", json={"query": "Find companies with low debt and ROE above 15%"})
    assert s.status_code == 200
    assert s.json()["match_count"] >= 0


def test_news_and_events():
    r = client.get("/api/news?limit=10")
    assert r.status_code == 200
    assert "stats" in r.json()

    e = client.get("/api/news/events")
    assert e.status_code == 200
    assert len(e.json()) >= 1


def test_predictions():
    r = client.get("/api/predictions/RELIANCE.NS?horizon=5")
    assert r.status_code == 200
    d = r.json()
    assert len(d["leaderboard"]) >= 4
    assert "ensemble_predicted_price" in d


def test_ai_agent_and_rag():
    r = client.post("/api/agent/chat", json={"message": "Compare TCS and Infosys", "symbol": "TCS.NS"})
    assert r.status_code == 200
    d = r.json()
    assert len(d["tool_trace"]) >= 1
    assert "reply" in d

    st = client.get("/api/agent/rag/stats")
    assert st.status_code == 200


def test_comparison():
    r = client.post("/api/comparison", json={"symbols": ["TCS.NS", "INFY.NS"], "period": "1y"})
    assert r.status_code == 200
    assert len(r.json()["companies"]) == 2


def test_demo_auth_watchlist_portfolio_alerts():
    login = client.post("/api/user/demo-login")
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    wl = client.get("/api/user/watchlist", headers=headers)
    assert wl.status_code == 200
    assert len(wl.json()["items"]) >= 1

    pf = client.get("/api/user/portfolio", headers=headers)
    assert pf.status_code == 200
    assert pf.json()["current_value"] > 0

    al = client.get("/api/user/alerts", headers=headers)
    assert al.status_code == 200


def test_report_generation():
    r = client.post("/api/reports/generate", json={"symbol": "RELIANCE.NS", "include_ml": False})
    assert r.status_code == 200
    data = r.json()
    assert data["id"] > 0
    pdf = client.get(data["pdf_url"])
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
