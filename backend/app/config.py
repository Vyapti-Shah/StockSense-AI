import os
from pathlib import Path
from dotenv import load_dotenv

# All paths strictly contained inside d:\Stock_researcher
ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
DATA_DIR = ROOT_DIR / "data"
REPORTS_DIR = DATA_DIR / "reports"
QDRANT_DIR = DATA_DIR / "qdrant_storage"
CACHE_DIR = ROOT_DIR / ".cache"
ARTIFACTS_DIR = BACKEND_DIR / "ml" / "artifacts"

# Redirect library caches strictly inside workspace folder
os.environ.setdefault("HF_HOME", str(CACHE_DIR / "huggingface"))
os.environ.setdefault("MPLCONFIGDIR", str(CACHE_DIR / "matplotlib"))
os.environ.setdefault("PIP_CACHE_DIR", str(CACHE_DIR / "pip"))
os.environ.setdefault("TMPDIR", str(ROOT_DIR / ".tmp"))
os.environ.setdefault("TEMP", str(ROOT_DIR / ".tmp"))
os.environ.setdefault("TMP", str(ROOT_DIR / ".tmp"))

for d in (DATA_DIR, REPORTS_DIR, QDRANT_DIR, CACHE_DIR, ARTIFACTS_DIR, ROOT_DIR / ".tmp"):
    d.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'stocksense.db').as_posix()}")
QDRANT_URL = os.getenv("QDRANT_URL", "")
REDIS_URL = os.getenv("REDIS_URL", "")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "stocksense-ai-local-dev-secret-2026")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Optional external APIs
UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "")
UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "")
UPSTOX_ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
USE_HF_FINBERT = os.getenv("USE_HF_FINBERT", "false").lower() == "true"

# Curated universe of liquid NSE Large & Mid-Cap stocks + Major Indian Indices
DEFAULT_STOCK_UNIVERSE = [
    {"symbol": "RELIANCE.NS", "short": "RELIANCE", "name": "Reliance Industries Ltd", "sector": "Energy", "industry": "Oil & Gas / Conglomerate", "exchange": "NSE"},
    {"symbol": "TCS.NS", "short": "TCS", "name": "Tata Consultancy Services Ltd", "sector": "Information Technology", "industry": "IT Services", "exchange": "NSE"},
    {"symbol": "INFY.NS", "short": "INFY", "name": "Infosys Ltd", "sector": "Information Technology", "industry": "IT Services", "exchange": "NSE"},
    {"symbol": "HDFCBANK.NS", "short": "HDFCBANK", "name": "HDFC Bank Ltd", "sector": "Banking & Finance", "industry": "Private Sector Bank", "exchange": "NSE"},
    {"symbol": "ICICIBANK.NS", "short": "ICICIBANK", "name": "ICICI Bank Ltd", "sector": "Banking & Finance", "industry": "Private Sector Bank", "exchange": "NSE"},
    {"symbol": "SBIN.NS", "short": "SBIN", "name": "State Bank of India", "sector": "Banking & Finance", "industry": "Public Sector Bank", "exchange": "NSE"},
    {"symbol": "BHARTIARTL.NS", "short": "BHARTIARTL", "name": "Bharti Airtel Ltd", "sector": "Telecom", "industry": "Telecom Services", "exchange": "NSE"},
    {"symbol": "ITC.NS", "short": "ITC", "name": "ITC Ltd", "sector": "FMCG", "industry": "Consumer Goods & Diversified", "exchange": "NSE"},
    {"symbol": "LT.NS", "short": "LT", "name": "Larsen & Toubro Ltd", "sector": "Infrastructure", "industry": "Engineering & Construction", "exchange": "NSE"},
    {"symbol": "WIPRO.NS", "short": "WIPRO", "name": "Wipro Ltd", "sector": "Information Technology", "industry": "IT Services", "exchange": "NSE"},
    {"symbol": "HCLTECH.NS", "short": "HCLTECH", "name": "HCL Technologies Ltd", "sector": "Information Technology", "industry": "IT Services", "exchange": "NSE"},
    {"symbol": "AXISBANK.NS", "short": "AXISBANK", "name": "Axis Bank Ltd", "sector": "Banking & Finance", "industry": "Private Sector Bank", "exchange": "NSE"},
    {"symbol": "KOTAKBANK.NS", "short": "KOTAKBANK", "name": "Kotak Mahindra Bank Ltd", "sector": "Banking & Finance", "industry": "Private Sector Bank", "exchange": "NSE"},
    {"symbol": "BAJFINANCE.NS", "short": "BAJFINANCE", "name": "Bajaj Finance Ltd", "sector": "Banking & Finance", "industry": "NBFC", "exchange": "NSE"},
    {"symbol": "MARUTI.NS", "short": "MARUTI", "name": "Maruti Suzuki India Ltd", "sector": "Automobiles", "industry": "Passenger Vehicles", "exchange": "NSE"},
    {"symbol": "TMPV.NS", "short": "TMPV", "name": "Tata Motors Passenger Vehicles", "sector": "Automobiles", "industry": "Automobiles", "exchange": "NSE"},
    {"symbol": "SUNPHARMA.NS", "short": "SUNPHARMA", "name": "Sun Pharmaceutical Industries", "sector": "Pharma", "industry": "Pharmaceuticals", "exchange": "NSE"},
    {"symbol": "HINDUNILVR.NS", "short": "HINDUNILVR", "name": "Hindustan Unilever Ltd", "sector": "FMCG", "industry": "Consumer Goods", "exchange": "NSE"},
    {"symbol": "ADANIENT.NS", "short": "ADANIENT", "name": "Adani Enterprises Ltd", "sector": "Energy", "industry": "Infrastructure & Energy", "exchange": "NSE"},
    {"symbol": "TITAN.NS", "short": "TITAN", "name": "Titan Company Ltd", "sector": "Consumer Discretionary", "industry": "Jewellery & Retail", "exchange": "NSE"},
    {"symbol": "NTPC.NS", "short": "NTPC", "name": "NTPC Ltd", "sector": "Power & Utilities", "industry": "Power Generation", "exchange": "NSE"},
    {"symbol": "POWERGRID.NS", "short": "POWERGRID", "name": "Power Grid Corp of India", "sector": "Power & Utilities", "industry": "Power Transmission", "exchange": "NSE"},
    {"symbol": "M&M.NS", "short": "M&M", "name": "Mahindra & Mahindra Ltd", "sector": "Automobiles", "industry": "SUVs & Tractors", "exchange": "NSE"},
    {"symbol": "ETERNAL.NS", "short": "ETERNAL", "name": "Eternal Ltd (Zomato)", "sector": "Consumer Tech", "industry": "Food Delivery & Quick Commerce", "exchange": "NSE"},
]

INDICES = [
    {"symbol": "^NSEI", "name": "NIFTY 50", "short": "NIFTY 50"},
    {"symbol": "^BSESN", "name": "SENSEX", "short": "SENSEX"},
    {"symbol": "^NSEBANK", "name": "BANK NIFTY", "short": "BANKNIFTY"},
]

# Legacy ticker aliases (e.g. ZOMATO -> ETERNAL, TATAMOTORS -> TMPV)
SYMBOL_ALIASES = {
    "ZOMATO": "ETERNAL.NS",
    "ZOMATO.NS": "ETERNAL.NS",
    "TATAMOTORS": "TMPV.NS",
    "TATAMOTORS.NS": "TMPV.NS",
    "NIFTY": "^NSEI",
    "NIFTY50": "^NSEI",
    "NIFTY 50": "^NSEI",
    "SENSEX": "^BSESN",
    "BANKNIFTY": "^NSEBANK",
    "BANK NIFTY": "^NSEBANK",
}
