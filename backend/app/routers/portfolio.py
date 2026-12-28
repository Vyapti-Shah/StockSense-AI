from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Watchlist, Portfolio, PortfolioHolding, PriceAlert, Company, NewsArticle
from app.schemas import RegisterRequest, LoginRequest, WatchlistAddRequest, HoldingCreateRequest, AlertCreateRequest
from app.auth import hash_password, verify_password, create_access_token, set_auth_cookie, get_current_user
from app.services.market_data import normalize_symbol, ensure_company, get_prices_df
from app.services.indicators import analyze_technicals
from app.services.portfolio_risk import compute_portfolio_analytics

router = APIRouter(prefix="/api/user", tags=["Auth, Watchlist, Portfolio & Alerts"])


def _get_or_create_portfolio(db: Session, user: User) -> Portfolio:
    p = db.query(Portfolio).filter(Portfolio.user_id == user.id).first()
    if not p:
        p = Portfolio(user_id=user.id, name="Primary Equity Portfolio", cash_balance=150000.0)
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


@router.post("/register")
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=email, full_name=payload.full_name.strip(), password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    _get_or_create_portfolio(db, user)
    token, max_age = create_access_token(user.id, user.email)
    set_auth_cookie(response, token, max_age)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "email": user.email, "full_name": user.full_name}}


@router.post("/login")
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token, max_age = create_access_token(user.id, user.email, remember_me=payload.remember_me)
    set_auth_cookie(response, token, max_age)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "email": user.email, "full_name": user.full_name}}


@router.post("/demo-login")
def demo_login(response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == "demo@stocksense.ai").first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo account not seeded yet")
    token, max_age = create_access_token(user.id, user.email, remember_me=True)
    set_auth_cookie(response, token, max_age)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "email": user.email, "full_name": user.full_name}}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name}


# ---- Watchlist ----
@router.get("/watchlist")
def get_watchlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Watchlist).filter(Watchlist.user_id == user.id).order_by(Watchlist.added_at.desc()).all()
    items = []
    pos_news, neg_news = 0, 0
    for w in rows:
        c = db.query(Company).filter(Company.symbol == w.symbol).first()
        df = get_prices_df(db, w.symbol, "1m")
        spark = [round(float(x), 2) for x in df["close"].tail(18).tolist()] if not df.empty else []
        art = db.query(NewsArticle).filter(NewsArticle.symbol == w.symbol).order_by(NewsArticle.published_at.desc()).first()
        sent_label = art.sentiment.label if (art and art.sentiment) else "Neutral"
        if sent_label == "Positive":
            pos_news += 1
        elif sent_label == "Negative":
            neg_news += 1
        items.append({
            "id": w.id,
            "symbol": w.symbol,
            "short_symbol": c.short_symbol if c else w.symbol.replace(".NS", ""),
            "name": c.name if c else w.symbol,
            "sector": c.sector if c else "Diversified",
            "last_price": c.last_price if c else None,
            "day_change": c.day_change if c else None,
            "day_change_pct": c.day_change_pct if c else None,
            "pe_ratio": c.pe_ratio if c else None,
            "notes": w.notes,
            "sparkline": spark,
            "latest_news": art.title if art else None,
            "news_sentiment": sent_label,
        })

    gainers = sum(1 for i in items if (i["day_change_pct"] or 0) > 0)
    losers = sum(1 for i in items if (i["day_change_pct"] or 0) < 0)
    ai_summary = (
        f"Your watchlist tracks {len(items)} NSE stocks: {gainers} advancing and {losers} declining today. "
        f"Latest news sentiment shows {pos_news} positive vs {neg_news} negative headlines across watched symbols."
    )
    return {"items": items, "ai_summary": ai_summary}


@router.post("/watchlist")
def add_watchlist(payload: WatchlistAddRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_symbol(payload.symbol)
    ensure_company(db, sym)
    exists = db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.symbol == sym).first()
    if exists:
        return {"status": "already_exists", "id": exists.id, "symbol": sym}
    w = Watchlist(user_id=user.id, symbol=sym, notes=payload.notes or "")
    db.add(w)
    db.commit()
    db.refresh(w)
    return {"status": "added", "id": w.id, "symbol": sym}


@router.delete("/watchlist/{symbol}")
def remove_watchlist(symbol: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_symbol(symbol)
    row = db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.symbol == sym).first()
    if not row:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(row)
    db.commit()
    return {"status": "removed", "symbol": sym}


# ---- Portfolio ----
@router.get("/portfolio")
def get_portfolio(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_or_create_portfolio(db, user)
    data = compute_portfolio_analytics(db, p)
    data["portfolio_name"] = p.name
    return data


@router.post("/portfolio/holdings")
def add_holding(payload: HoldingCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_or_create_portfolio(db, user)
    sym = normalize_symbol(payload.symbol)
    ensure_company(db, sym)
    h = PortfolioHolding(
        portfolio_id=p.id,
        symbol=sym,
        quantity=payload.quantity,
        purchase_price=payload.purchase_price,
        purchase_date=payload.purchase_date,
        notes=payload.notes or "",
    )
    db.add(h)
    db.commit()
    db.refresh(h)
    return {"status": "added", "id": h.id, "symbol": sym}


@router.delete("/portfolio/holdings/{holding_id}")
def delete_holding(holding_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_or_create_portfolio(db, user)
    h = db.query(PortfolioHolding).filter(PortfolioHolding.id == holding_id, PortfolioHolding.portfolio_id == p.id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Holding not found")
    db.delete(h)
    db.commit()
    return {"status": "deleted", "id": holding_id}


# ---- Alerts ----
@router.get("/alerts")
def get_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(PriceAlert).filter(PriceAlert.user_id == user.id).order_by(PriceAlert.created_at.desc()).all()
    items = []
    for a in rows:
        c = db.query(Company).filter(Company.symbol == a.symbol).first()
        ltp = c.last_price if c else None
        triggered = a.triggered
        if not triggered and a.is_active and c and ltp is not None:
            if a.alert_type == "PRICE_ABOVE" and ltp >= a.threshold:
                triggered = True
            elif a.alert_type == "PRICE_BELOW" and ltp <= a.threshold:
                triggered = True
            elif a.alert_type in ("RSI_ABOVE", "RSI_BELOW"):
                df = get_prices_df(db, a.symbol, "6m")
                if len(df) > 20:
                    rsi = analyze_technicals(df).get("rsi_14")
                    if rsi is not None and ((a.alert_type == "RSI_ABOVE" and rsi >= a.threshold) or (a.alert_type == "RSI_BELOW" and rsi <= a.threshold)):
                        triggered = True
            if triggered:
                a.triggered = True
                a.triggered_at = datetime.utcnow()
                db.commit()

        items.append({
            "id": a.id,
            "symbol": a.symbol,
            "short_symbol": c.short_symbol if c else a.symbol.replace(".NS", ""),
            "alert_type": a.alert_type,
            "threshold": a.threshold,
            "current_price": ltp,
            "message": a.message,
            "is_active": a.is_active,
            "triggered": triggered,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        })
    return items


@router.post("/alerts")
def create_alert(payload: AlertCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_symbol(payload.symbol)
    ensure_company(db, sym)
    a = PriceAlert(
        user_id=user.id,
        symbol=sym,
        alert_type=payload.alert_type.upper(),
        threshold=payload.threshold,
        message=payload.message or f"Smart alert for {sym}: {payload.alert_type} {payload.threshold}",
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "symbol": sym, "alert_type": a.alert_type, "threshold": a.threshold}


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(a)
    db.commit()
    return {"status": "deleted", "id": alert_id}
