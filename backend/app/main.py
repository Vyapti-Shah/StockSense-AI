"""StockSense AI FastAPI Entrypoint."""
import asyncio
import json
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine, SessionLocal
from app.models import User
from app.services.briefing import generate_user_briefing, send_briefing_email
from app.services.alert_engine import scan_all_user_alerts
from app.routers import market, analysis, news, predictions, agent, comparison, portfolio, reports, auth_routes, briefing_routes, debate_routes, copilot_routes, alerts_routes


async def _daily_briefing_scheduler():
    """Lightweight background scheduler running smart alert monitoring & opted-in morning briefings every minute."""
    while True:
        try:
            now_hm = datetime.now().strftime("%H:%M")
            db = SessionLocal()
            try:
                # Monitor all active compound price/RSI/volume/news alerts
                scan_all_user_alerts(db, user_id=None)

                users = db.query(User).filter(User.is_active == True).all()
                for u in users:
                    try:
                        prefs = json.loads(u.preferences_json or "{}")
                    except Exception:
                        prefs = {}
                    if not prefs.get("daily_email_enabled", True):
                        continue
                    target = prefs.get("briefing_time", "08:30")
                    if now_hm == target:
                        res = generate_user_briefing(db, u, force=False)
                        if not res.get("email_sent"):
                            from app.models import DailyBriefing
                            rec = db.query(DailyBriefing).filter(DailyBriefing.id == res["id"]).first()
                            if rec:
                                send_briefing_email(db, rec, u)
            finally:
                db.close()
        except Exception:
            pass
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    sched_task = asyncio.create_task(_daily_briefing_scheduler())
    try:
        yield
    finally:
        sched_task.cancel()


app = FastAPI(
    title="StockSense AI — Stock Market Research Assistant",
    description="Unified platform combining live charts, fundamental & technical analysis, FinBERT news sentiment, walk-forward ML forecasting, Qdrant RAG AI agent, peer comparison, portfolio risk analytics, and PDF research reports.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(briefing_routes.router)
app.include_router(debate_routes.router)
app.include_router(copilot_routes.router)
app.include_router(alerts_routes.router)
app.include_router(market.router)
app.include_router(analysis.router)
app.include_router(news.router)
app.include_router(predictions.router)
app.include_router(agent.router)
app.include_router(comparison.router)
app.include_router(portfolio.router)
app.include_router(reports.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "StockSense AI Backend",
        "version": "1.0.0",
    }
