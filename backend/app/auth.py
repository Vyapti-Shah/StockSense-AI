"""Secure Authentication Utilities: Argon2id password hashing (with transparent bcrypt legacy upgrade),
JWT tokens stored in HttpOnly cookies (and Bearer header fallback), password strength validation,
email validation, and sliding-window login/reset rate limiting.
"""
import re
import time
import hashlib
import secrets
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import bcrypt
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.config import JWT_SECRET_KEY, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from app.database import get_db
from app.models import User

AUTH_COOKIE_NAME = "stocksense_access_token"
bearer_scheme = HTTPBearer(auto_error=False)
_argon2 = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# Sliding-window in-memory rate limiter for auth endpoints
_attempts: Dict[str, List[float]] = defaultdict(list)


def check_rate_limit(key: str, max_attempts: int = 12, window_seconds: int = 300):
    now = time.time()
    bucket = [ts for ts in _attempts[key] if now - ts < window_seconds]
    if len(bucket) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many attempts. Please wait a few minutes before retrying.",
        )
    bucket.append(now)
    _attempts[key] = bucket


def clear_rate_limit(key: str):
    _attempts.pop(key, None)


def validate_email_format(email: str) -> str:
    clean = (email or "").strip().lower()
    if not EMAIL_REGEX.match(clean):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    return clean


def validate_password_strength(password: str):
    pw = password or ""
    if len(pw) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", pw):
        raise HTTPException(status_code=400, detail="Password must contain at least one letter.")
    if not re.search(r"\d", pw):
        raise HTTPException(status_code=400, detail="Password must contain at least one number.")


def hash_password(password: str) -> str:
    """Hash password using Argon2id (recommended OWASP standard)."""
    return _argon2.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify Argon2id hash (with fallback for legacy bcrypt hashes)."""
    if not password_hash:
        return False
    if password_hash.startswith("$argon2"):
        try:
            return _argon2.verify(password_hash, password)
        except (VerifyMismatchError, InvalidHashError):
            return False
    # Legacy bcrypt compatibility
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def needs_rehash(password_hash: str) -> bool:
    if not password_hash or not password_hash.startswith("$argon2"):
        return True
    try:
        return _argon2.check_needs_rehash(password_hash)
    except Exception:
        return False


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(user_id: int, email: str, remember_me: bool = False) -> tuple[str, int]:
    minutes = ACCESS_TOKEN_EXPIRE_MINUTES * (30 if remember_me else 1)  # 30 days if remember me else 24h
    expire = datetime.utcnow() + timedelta(minutes=minutes)
    payload = {"sub": str(user_id), "email": email, "exp": expire, "iat": datetime.utcnow()}
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM), minutes * 60


def set_auth_cookie(response: Response, token: str, max_age_seconds: int):
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # Set True behind HTTPS in production deployment
        max_age=max_age_seconds,
        path="/",
    )


def clear_auth_cookie(response: Response):
    response.delete_cookie(key=AUTH_COOKIE_NAME, path="/", samesite="lax")


def _extract_token(request: Request, credentials: Optional[HTTPAuthorizationCredentials]) -> Optional[str]:
    if credentials and credentials.credentials:
        return credentials.credentials
    cookie_token = request.cookies.get(AUTH_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    return None


def _decode_user(token: Optional[str], db: Session) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = int(payload.get("sub", "0"))
        if user_id <= 0:
            return None
        return db.query(User).filter(User.id == user_id, User.is_active == True).first()
    except Exception:
        return None


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = _extract_token(request, credentials)
    user = _decode_user(token, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    return user


def get_optional_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    token = _extract_token(request, credentials)
    return _decode_user(token, db)
