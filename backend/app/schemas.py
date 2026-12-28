from datetime import date, datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=4)
    full_name: str = Field(..., min_length=2)
    password: str = Field(..., min_length=6)
    confirm_password: Optional[str] = None
    terms_accepted: bool = True


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)
    confirm_password: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    avatar_url: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)
    confirm_password: Optional[str] = None


class WatchlistAddRequest(BaseModel):
    symbol: str
    notes: Optional[str] = ""


class HoldingCreateRequest(BaseModel):
    symbol: str
    quantity: float = Field(..., gt=0)
    purchase_price: float = Field(..., gt=0)
    purchase_date: date
    notes: Optional[str] = ""


class TradeRequest(BaseModel):
    symbol: str
    tx_type: str  # BUY or SELL
    quantity: float = Field(..., gt=0)
    price: Optional[float] = None
    notes: Optional[str] = ""


class RecentlyViewedRequest(BaseModel):
    symbol: str


class AlertCreateRequest(BaseModel):
    symbol: str
    alert_type: str  # PRICE_ABOVE, PRICE_BELOW, RSI_ABOVE, RSI_BELOW, SENTIMENT_SHIFT, VOLUME_SPIKE
    threshold: float
    message: Optional[str] = ""


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=2)
    symbol: Optional[str] = None
    conversation_id: Optional[int] = None
    history: Optional[List[dict]] = []


class ScreenerRequest(BaseModel):
    query: str = Field(..., min_length=3)


class PredictRequest(BaseModel):
    symbol: str
    horizon_days: int = Field(default=5, ge=1, le=30)
    models: Optional[List[str]] = None
    force_retrain: bool = False


class CompareRequest(BaseModel):
    symbols: List[str] = Field(..., min_length=2, max_length=6)
    period: str = "1y"


class ReportRequest(BaseModel):
    symbol: str
    include_ml: bool = True


class DocumentIngestRequest(BaseModel):
    symbol: str
    title: str
    doc_type: str = "earnings_release"
    period: str = "FY2026"
    source: str = "User Upload"
    content: str = Field(..., min_length=30)
