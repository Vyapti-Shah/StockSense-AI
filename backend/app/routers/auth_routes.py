"""Dedicated Authentication, Profile Management & User-Isolated Dashboard APIs.
Implements:
  POST   /auth/register
  POST   /auth/login
  POST   /auth/logout
  GET    /auth/me
  POST   /auth/forgot-password
  POST   /auth/reset-password
  POST   /auth/demo-login
  PUT    /users/profile
  PUT    /users/password
  DELETE /users/account
  GET    /users/dashboard
  POST   /users/recently-viewed
  GET    /users/recently-viewed
  GET    /users/conversations
  DELETE /users/conversations/{conv_id}
  POST   /users/trade
  GET    /users/transactions
"""
import json
from datetime import datetime, date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    User, Portfolio, PortfolioHolding, PortfolioTransaction, Watchlist,
    PriceAlert, ResearchReport, RecentlyViewedStock, ChatConversation,
    PasswordResetToken, Company, NewsArticle,
)
from app.schemas import (
    RegisterRequest, LoginRequest, ForgotPasswordRequest, ResetPasswordRequest,
    ProfileUpdateRequest, PasswordChangeRequest, TradeRequest, RecentlyViewedRequest,
)
from app.auth import (
    hash_password, verify_password, needs_rehash, create_access_token,
    set_auth_cookie, clear_auth_cookie, get_current_user,
    validate_email_format, validate_password_strength,
    check_rate_limit, clear_rate_limit, generate_reset_token, hash_reset_token,
)
from app.services.market_data import normalize_symbol, ensure_company, get_prices_df
from app.services.portfolio_risk import compute_portfolio_analytics

router = APIRouter(tags=["Auth & User Profiles"])


def serialize_user(u: User) -> dict:
    try:
        prefs = json.loads(u.preferences_json or "{}")
    except Exception:
        prefs = {}
    return {
        "id": u.id,
        "user_id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "name": u.full_name,
        "first_name": u.first_name or (u.full_name.split(" ", 1)[0] if u.full_name else ""),
        "last_name": u.last_name or (u.full_name.split(" ", 1)[1] if u.full_name and " " in u.full_name else ""),
        "company": u.company or "",
        "phone": u.phone or "",
        "address": u.address or "",
        "country": u.country or "India",
        "city": u.city or "",
        "state": u.state or "",
        "zip_code": u.zip_code or "",
        "avatar_url": u.avatar_url or "",
        "email_verified": bool(u.email_verified),
        "terms_accepted": bool(u.terms_accepted),
        "preferences": prefs,
        "workspace_state": prefs.get("workspace_state", {}),
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "updated_at": u.updated_at.isoformat() if u.updated_at else None,
    }


def _get_or_create_portfolio(db: Session, user: User) -> Portfolio:
    p = db.query(Portfolio).filter(Portfolio.user_id == user.id).first()
    if not p:
        p = Portfolio(user_id=user.id, name=f"{user.full_name}'s Portfolio", cash_balance=100000.0)
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    email = validate_email_format(payload.email)
    if not payload.terms_accepted:
        raise HTTPException(status_code=400, detail="You must agree to the Terms & Conditions.")
    if payload.confirm_password is not None and payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    validate_password_strength(payload.password)

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="This email address is already registered.")

    full_name = payload.full_name.strip()
    parts = full_name.split(" ", 1)
    user = User(
        email=email,
        full_name=full_name,
        first_name=parts[0],
        last_name=parts[1] if len(parts) > 1 else "",
        password_hash=hash_password(payload.password),  # Argon2id
        email_verified=True,
        terms_accepted=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    _get_or_create_portfolio(db, user)

    token, max_age = create_access_token(user.id, user.email, remember_me=False)
    set_auth_cookie(response, token, max_age)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = validate_email_format(payload.email)
    client_ip = request.client.host if request.client else "local"
    rl_key = f"login:{client_ip}:{email}"
    check_rate_limit(rl_key, max_attempts=12, window_seconds=300)

    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email address or password.")

    clear_rate_limit(rl_key)

    # Transparent upgrade from legacy bcrypt to Argon2id
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
        db.commit()

    token, max_age = create_access_token(user.id, user.email, remember_me=payload.remember_me)
    set_auth_cookie(response, token, max_age)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.post("/auth/demo-login")
def demo_login(response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == "demo@stocksense.ai").first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo account not seeded yet.")
    token, max_age = create_access_token(user.id, user.email, remember_me=True)
    set_auth_cookie(response, token, max_age)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.post("/auth/logout")
def logout(response: Response):
    clear_auth_cookie(response)
    return {"status": "logged_out"}


@router.get("/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    email = validate_email_format(payload.email)
    client_ip = request.client.host if request.client else "local"
    check_rate_limit(f"forgot:{client_ip}:{email}", max_attempts=6, window_seconds=300)

    user = db.query(User).filter(User.email == email).first()
    if not user:
        # Generic response prevents email enumeration
        return {
            "message": "If an account exists with this email, a password reset token has been generated.",
            "dev_reset_token": None,
        }

    raw_token = generate_reset_token()
    db.add(PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(raw_token),
        expires_at=datetime.utcnow() + timedelta(minutes=30),
        used=False,
    ))
    db.commit()

    return {
        "message": "Password reset token generated (valid for 30 minutes). In production this would be emailed to you.",
        "dev_reset_token": raw_token,
    }


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    if payload.confirm_password is not None and payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    validate_password_strength(payload.new_password)

    tok_hash = hash_reset_token(payload.token.strip())
    rec = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == tok_hash,
        PasswordResetToken.used == False,
    ).first()
    if not rec or rec.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")

    user = db.query(User).filter(User.id == rec.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.password_hash = hash_password(payload.new_password)
    rec.used = True
    db.commit()
    return {"status": "password_reset_successful", "email": user.email}


# ---- User Profile Management ----
@router.put("/users/profile")
def update_profile(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.email is not None:
        new_email = validate_email_format(payload.email)
        if new_email != user.email:
            if db.query(User).filter(User.email == new_email, User.id != user.id).first():
                raise HTTPException(status_code=409, detail="That email address is already taken.")
            user.email = new_email

    for field in ("first_name", "last_name", "company", "phone", "address", "country", "city", "state", "zip_code"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(user, field, str(val).strip())

    if payload.full_name is not None and payload.full_name.strip():
        user.full_name = payload.full_name.strip()
    elif payload.first_name is not None or payload.last_name is not None:
        combined = f"{user.first_name or ''} {user.last_name or ''}".strip()
        if combined:
            user.full_name = combined

    if payload.avatar_url is not None:
        if len(payload.avatar_url) > 350_000:
            raise HTTPException(status_code=400, detail="Profile image is too large (max ~250KB).")
        user.avatar_url = payload.avatar_url

    if payload.preferences is not None:
        try:
            cur = json.loads(user.preferences_json or "{}")
        except Exception:
            cur = {}
        cur.update(payload.preferences)
        user.preferences_json = json.dumps(cur)

    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return {"status": "updated", "user": serialize_user(user)}


@router.put("/users/password")
def change_password(payload: PasswordChangeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.confirm_password is not None and payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")
    validate_password_strength(payload.new_password)
    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.utcnow()
    db.commit()
    return {"status": "password_updated"}


@router.delete("/users/account")
def delete_account(response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(user)
    db.commit()
    clear_auth_cookie(response)
    return {"status": "account_deleted"}


# ---- Per-User Persistent Workspace State (restore exact last view on next login) ----
ALLOWED_WORKSPACE_KEYS = {
    "last_route", "selected_symbol", "analysis_tab", "chart_period", "chart_mode",
    "show_sma", "compare_a", "compare_b", "compare_period", "forecast_horizon",
    "screener_query", "copilot_doc_id", "news_scope", "news_filter", "debate_symbol",
    "debate_focus", "last_conversation_id",
}


@router.get("/users/workspace")
def get_workspace_state(user: User = Depends(get_current_user)):
    try:
        prefs = json.loads(user.preferences_json or "{}")
    except Exception:
        prefs = {}
    return prefs.get("workspace_state", {})


@router.put("/users/workspace")
def save_workspace_state(payload: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        prefs = json.loads(user.preferences_json or "{}")
    except Exception:
        prefs = {}
    ws = prefs.get("workspace_state", {})
    if not isinstance(ws, dict):
        ws = {}
    for k, v in (payload or {}).items():
        if k in ALLOWED_WORKSPACE_KEYS:
            ws[k] = v
    ws["updated_at"] = datetime.utcnow().isoformat()
    prefs["workspace_state"] = ws
    user.preferences_json = json.dumps(prefs)
    user.updated_at = datetime.utcnow()
    db.commit()
    return {"status": "saved", "workspace_state": ws}


# ---- Recently Viewed Stocks (strictly per user_id) ----
@router.post("/users/recently-viewed")
def track_recently_viewed(payload: RecentlyViewedRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sym = normalize_symbol(payload.symbol)
    if sym.startswith("^"):
        return {"status": "ignored_index"}
    existing = db.query(RecentlyViewedStock).filter(
        RecentlyViewedStock.user_id == user.id,
        RecentlyViewedStock.symbol == sym,
    ).first()
    if existing:
        existing.viewed_at = datetime.utcnow()
    else:
        db.add(RecentlyViewedStock(user_id=user.id, symbol=sym, viewed_at=datetime.utcnow()))
    db.commit()
    return {"status": "tracked", "symbol": sym}


@router.get("/users/recently-viewed")
def get_recently_viewed(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(RecentlyViewedStock)
        .filter(RecentlyViewedStock.user_id == user.id)
        .order_by(RecentlyViewedStock.viewed_at.desc())
        .limit(10)
        .all()
    )
    out = []
    for r in rows:
        c = db.query(Company).filter(Company.symbol == r.symbol).first()
        if not c:
            continue
        out.append({
            "symbol": c.symbol,
            "short_symbol": c.short_symbol,
            "name": c.name,
            "last_price": c.last_price,
            "day_change_pct": c.day_change_pct,
            "viewed_at": r.viewed_at.isoformat() if r.viewed_at else None,
        })
    return out


# ---- Saved AI Conversations (strictly per user_id) ----
@router.get("/users/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == user.id)
        .order_by(ChatConversation.updated_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "title": r.title,
            "messages": json.loads(r.messages_json or "[]"),
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    ]


@router.delete("/users/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(ChatConversation).filter(
        ChatConversation.id == conv_id,
        ChatConversation.user_id == user.id,
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(row)
    db.commit()
    return {"status": "deleted", "id": conv_id}


# ---- Quick Paper Trade (Buy / Sell -> strictly updates authenticated user's portfolio & transactions) ----
@router.post("/users/trade")
def execute_paper_trade(payload: TradeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tx_type = payload.tx_type.upper()
    if tx_type not in ("BUY", "SELL"):
        raise HTTPException(status_code=400, detail="tx_type must be BUY or SELL.")
    sym = normalize_symbol(payload.symbol)
    comp = ensure_company(db, sym)
    if not comp or not comp.last_price:
        raise HTTPException(status_code=404, detail="Stock price unavailable.")

    exec_price = float(payload.price) if payload.price and payload.price > 0 else float(comp.last_price)
    qty = float(payload.quantity)
    total = round(qty * exec_price, 2)
    portfolio = _get_or_create_portfolio(db, user)

    if tx_type == "BUY":
        if portfolio.cash_balance < total:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient cash balance (available ₹{portfolio.cash_balance:,.2f}, required ₹{total:,.2f}).",
            )
        portfolio.cash_balance = round(portfolio.cash_balance - total, 2)
        existing = db.query(PortfolioHolding).filter(
            PortfolioHolding.portfolio_id == portfolio.id,
            PortfolioHolding.symbol == sym,
        ).first()
        if existing:
            new_qty = existing.quantity + qty
            avg_price = ((existing.quantity * existing.purchase_price) + total) / new_qty
            existing.quantity = round(new_qty, 4)
            existing.purchase_price = round(avg_price, 2)
        else:
            db.add(PortfolioHolding(
                portfolio_id=portfolio.id,
                symbol=sym,
                quantity=qty,
                purchase_price=exec_price,
                purchase_date=date.today(),
                notes=payload.notes or "Quick paper trade",
            ))
    else:
        holdings = db.query(PortfolioHolding).filter(
            PortfolioHolding.portfolio_id == portfolio.id,
            PortfolioHolding.symbol == sym,
        ).order_by(PortfolioHolding.id.asc()).all()
        total_owned = sum(h.quantity for h in holdings)
        if total_owned < qty:
            raise HTTPException(status_code=400, detail=f"Insufficient shares owned ({total_owned} available).")
        remaining = qty
        for h in holdings:
            if remaining <= 0:
                break
            if h.quantity <= remaining:
                remaining -= h.quantity
                db.delete(h)
            else:
                h.quantity = round(h.quantity - remaining, 4)
                remaining = 0
        portfolio.cash_balance = round(portfolio.cash_balance + total, 2)

    tx = PortfolioTransaction(
        user_id=user.id,
        portfolio_id=portfolio.id,
        symbol=sym,
        tx_type=tx_type,
        quantity=qty,
        price=exec_price,
        total_amount=total,
        notes=payload.notes or f"{tx_type} via Personal Dashboard",
    )
    db.add(tx)
    db.commit()
    return {
        "status": "executed",
        "tx_type": tx_type,
        "symbol": sym,
        "quantity": qty,
        "price": exec_price,
        "total": total,
        "cash_balance": portfolio.cash_balance,
    }


@router.get("/users/transactions")
def list_transactions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(PortfolioTransaction)
        .filter(PortfolioTransaction.user_id == user.id)
        .order_by(PortfolioTransaction.executed_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "tx_type": r.tx_type,
            "quantity": r.quantity,
            "price": r.price,
            "total_amount": r.total_amount,
            "executed_at": r.executed_at.isoformat() if r.executed_at else None,
        }
        for r in rows
    ]


# ---- Aggregated Personal Dashboard Payload (strictly isolated by verified user.id!) ----
@router.get("/users/dashboard")
def get_personal_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    portfolio = _get_or_create_portfolio(db, user)
    pf_data = compute_portfolio_analytics(db, portfolio)

    # User's isolated watchlist
    wl_rows = db.query(Watchlist).filter(Watchlist.user_id == user.id).order_by(Watchlist.added_at.desc()).all()
    watchlist = []
    for w in wl_rows:
        c = db.query(Company).filter(Company.symbol == w.symbol).first()
        df = get_prices_df(db, w.symbol, "1m")
        spark = [round(float(x), 2) for x in df["close"].tail(18).tolist()] if not df.empty else []
        watchlist.append({
            "symbol": w.symbol,
            "short_symbol": c.short_symbol if c else w.symbol.replace(".NS", ""),
            "name": c.name if c else w.symbol,
            "last_price": c.last_price if c else None,
            "day_change_pct": c.day_change_pct if c else None,
            "sparkline": spark,
        })

    # User's isolated recently viewed
    rv_rows = (
        db.query(RecentlyViewedStock)
        .filter(RecentlyViewedStock.user_id == user.id)
        .order_by(RecentlyViewedStock.viewed_at.desc())
        .limit(6)
        .all()
    )
    recently_viewed = []
    for r in rv_rows:
        c = db.query(Company).filter(Company.symbol == r.symbol).first()
        if c:
            recently_viewed.append({
                "symbol": c.symbol,
                "short_symbol": c.short_symbol,
                "last_price": c.last_price,
                "day_change_pct": c.day_change_pct,
                "viewed_at": r.viewed_at.isoformat() if r.viewed_at else None,
            })

    # User's isolated alerts
    alert_rows = (
        db.query(PriceAlert)
        .filter(PriceAlert.user_id == user.id)
        .order_by(PriceAlert.created_at.desc())
        .limit(8)
        .all()
    )
    alerts = [{
        "id": a.id,
        "symbol": a.symbol,
        "short_symbol": a.symbol.replace(".NS", ""),
        "alert_type": a.alert_type,
        "threshold": a.threshold,
        "triggered": a.triggered,
        "message": a.message,
    } for a in alert_rows]

    # User's isolated reports
    rep_rows = (
        db.query(ResearchReport)
        .filter(ResearchReport.user_id == user.id)
        .order_by(ResearchReport.generated_at.desc())
        .limit(6)
        .all()
    )
    reports = [{
        "id": r.id,
        "symbol": r.symbol,
        "title": r.title,
        "generated_at": r.generated_at.isoformat() if r.generated_at else None,
        "pdf_url": f"/api/reports/{r.id}/pdf",
    } for r in rep_rows]

    # User's isolated saved AI conversations
    conv_rows = (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == user.id)
        .order_by(ChatConversation.updated_at.desc())
        .limit(6)
        .all()
    )
    conversations = [{
        "id": cv.id,
        "symbol": cv.symbol,
        "title": cv.title,
        "message_count": len(json.loads(cv.messages_json or "[]")),
        "updated_at": cv.updated_at.isoformat() if cv.updated_at else None,
    } for cv in conv_rows]

    # User's isolated recent transactions
    tx_rows = (
        db.query(PortfolioTransaction)
        .filter(PortfolioTransaction.user_id == user.id)
        .order_by(PortfolioTransaction.executed_at.desc())
        .limit(8)
        .all()
    )
    transactions = [{
        "id": t.id,
        "symbol": t.symbol,
        "short_symbol": t.symbol.replace(".NS", ""),
        "tx_type": t.tx_type,
        "quantity": t.quantity,
        "price": t.price,
        "total_amount": t.total_amount,
        "executed_at": t.executed_at.isoformat() if t.executed_at else None,
    } for t in tx_rows]

    return {
        "user": serialize_user(user),
        "portfolio": pf_data,
        "watchlist": watchlist,
        "recently_viewed": recently_viewed,
        "alerts": alerts,
        "reports": reports,
        "conversations": conversations,
        "transactions": transactions,
    }
