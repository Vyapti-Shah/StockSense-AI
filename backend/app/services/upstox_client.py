"""Optional Upstox API v2 + Company Fundamentals adapter.
Activates automatically when UPSTOX_ACCESS_TOKEN is configured in .env.
"""
from typing import Optional, Dict, Any
import httpx
from app.config import UPSTOX_ACCESS_TOKEN

UPSTOX_BASE = "https://api.upstox.com/v2"


class UpstoxClient:
    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token or UPSTOX_ACCESS_TOKEN

    @property
    def is_configured(self) -> bool:
        return bool(self.access_token and len(self.access_token) > 10)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }

    def get_market_quote(self, instrument_key: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.get(
                    f"{UPSTOX_BASE}/market-quote/quotes",
                    params={"instrument_key": instrument_key},
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    return r.json().get("data")
        except Exception:
            return None
        return None

    def get_historical_candles(self, instrument_key: str, interval: str = "day", to_date: str = "", from_date: str = "") -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            with httpx.Client(timeout=10.0) as client:
                url = f"{UPSTOX_BASE}/historical-candle/{instrument_key}/{interval}/{to_date}/{from_date}"
                r = client.get(url, headers=self._headers())
                if r.status_code == 200:
                    return r.json().get("data")
        except Exception:
            return None
        return None

    def status(self) -> Dict[str, Any]:
        return {
            "provider": "Upstox API",
            "configured": self.is_configured,
            "note": (
                "Active — live quotes and historical candles enabled."
                if self.is_configured
                else "Optional adapter ready. Add UPSTOX_ACCESS_TOKEN in .env to enable; currently using yfinance live market feed."
            ),
        }
