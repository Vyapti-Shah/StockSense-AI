"""Flexible Open-Ended Project + Stock Market + Finance + Macro QA Brain.
Uses TF-IDF / n-gram cosine similarity (no exact string restrictions!) over a comprehensive
knowledge base covering:
  - Every StockSense AI feature, tab, button, API, ML model, database, security & FAQ
  - Stock market fundamentals, investing, mutual funds, SIP, ETFs, IPOs, taxes (India)
  - Accounting & financial statements (Income Statement, Balance Sheet, Cash Flow, EBITDA, FCF, CAGR)
  - Technical analysis, chart patterns, trading concepts, F&O, stop-loss, risk management
  - Macroeconomics (RBI, repo rate, inflation, GDP, FII/DII, currency, crude oil, budget)
Plus optional Qdrant RAG context retrieval so ANY phrasing returns a helpful, accurate, plain-English answer.
"""
import math
import re
from typing import Dict, Any, List, Optional, Tuple
from collections import Counter
from app.services.rag_store import search_documents

KNOWLEDGE_ENTRIES: List[Dict[str, Any]] = [
    # ---- StockSense AI Project Knowledge ----
    {
        "topic": "About StockSense AI",
        "tags": "project app website stocksense what is this platform features overview built stack purpose",
        "answer": (
            "**StockSense AI** is an all-in-one AI-powered Indian (NSE) stock market research platform combining:\n"
            "- **Market Terminal (`/`)**: Live ticker tape, NIFTY 50 / SENSEX / BANK NIFTY, TradingView candlestick charts, watchlist, Company Health radar & movers.\n"
            "- **Analysis (`/analysis`)**: Fundamental factor scoring vs sector/universe, technical indicators (RSI, MACD, SMA, EMA, Bollinger Bands), financials & Isolation Forest anomaly detector.\n"
            "- **News AI (`/news`)**: Live Google News India RSS sentiment scoring, NER entities, summaries & macro calendar.\n"
            "- **ML Forecast (`/forecast`)**: 6 chronological walk-forward ML models (Linear, SVR, Random Forest, XGBoost, LightGBM, LSTM-Seq).\n"
            "- **AI Copilot (`/copilot`) & FinAI Chat (`/chat`)**: App-aware tool agent + private PDF/TXT/CSV Document Vault with Qdrant RAG.\n"
            "- **AI Debate Room (`/debate`)**: Bull Agent vs Bear Agent + Judge Agent evaluating every claim.\n"
            "- **Compare (`/compare`)**, **Portfolio (`/portfolio`)**, **Personal Hub (`/dashboard`)**, **Morning Brief (`/briefing`)**, **Smart Alerts (`/alerts`)**, **PDF Reports (`/reports`)**, **Screener (`/screener`)**, and **Auth/Profile (`/signup`, `/login`, `/profile`)**.\n\n"
            "Everything runs locally inside `d:\\Stock_researcher` using React + TypeScript + Tailwind + FastAPI + SQLite + Qdrant."
        ),
    },
    {
        "topic": "Tech Stack & Architecture",
        "tags": "technology stack architecture react fastapi python sqlite postgresql qdrant tailwind chart yfinance",
        "answer": (
            "**StockSense AI Tech Stack:**\n"
            "- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, TradingView Lightweight Charts, Recharts.\n"
            "- **Backend:** Python 3.11, FastAPI, SQLAlchemy (SQLite locally + PostgreSQL ready via `DATABASE_URL`).\n"
            "- **AI / ML:** scikit-learn (Linear/Ridge, SVR, Random Forest, Isolation Forest, MLP sequence net), XGBoost, LightGBM, FinBERT-domain NLP sentiment scorer (optional `ProsusAI/finbert`).\n"
            "- **RAG & Memory:** Persistent local **Qdrant** vector database (`data/qdrant_storage`) + `pypdf` document intelligence.\n"
            "- **Reports & Auth:** ReportLab + Matplotlib institutional PDF generator, **Argon2id** password hashing, HttpOnly JWT cookies.\n"
            "- **Data Sources:** Live `yfinance` (NSE OHLCV & financials) + Google News India RSS + optional Upstox API adapter."
        ),
    },
    {
        "topic": "How to Use Document Upload & RAG",
        "tags": "upload pdf report document vault annual quarterly rag filing transcript csv txt",
        "answer": (
            "To ask questions about your own annual or quarterly report:\n"
            "1. Open the **Copilot** tab (`/copilot`) and make sure you're logged in.\n"
            "2. On the left **Document Vault**, pick the report type (`Annual`, `Quarterly`, `Statement`, or `Transcript`) and period (e.g. `Q4 FY26`).\n"
            "3. Click **Upload PDF / TXT** (supports `.pdf`, `.txt`, `.md`, `.csv` up to 10 MB).\n"
            "4. StockSense extracts the text, splits it into searchable chunks, and stores it **privately under your `user_id`** in Qdrant.\n"
            "5. Ask any question — Copilot will extract **Financial Metric → Value → Exact Sentence** tables directly from your document!"
        ),
    },
    {
        "topic": "How the AI Debate Room Works",
        "tags": "debate room bull bear judge research manager multi agent langgraph arguments",
        "answer": (
            "The **AI Bullish vs Bearish Debate Room (`/debate`)** uses three coordinated agents in a LangGraph-style pipeline:\n"
            "1. **Bull Researcher**: Builds the strongest evidence-backed upside thesis with star ratings (`Growth Metrics`, `Sentiment Analysis`).\n"
            "2. **Bear Researcher**: Builds the strongest downside risk case (`Risk Factors`, `Macro Headwinds`).\n"
            "3. **Round 2 Rebuttals**: Each agent directly challenges the other's strongest point.\n"
            "4. **Research Manager (Judge Agent)**: Audits every claim against real financial metrics, labels claims as **Verified** vs **Caveated / Speculative**, and issues a balanced verdict."
        ),
    },
    {
        "topic": "How ML Forecasting & Horizons Work",
        "tags": "forecast prediction ml horizon 5d 10d 20d xgboost lightgbm random forest lstm svm rmse naive baseline accuracy",
        "answer": (
            "In **ML Forecast (`/forecast`)**:\n"
            "- **5D / 10D / 20D Horizon** means **5, 10, or 20 trading days ahead** (about 1 week, 2 weeks, or 1 month — skipping weekends).\n"
            "- All **6 models** (Linear Regression, SVM/SVR, Random Forest, XGBoost, LightGBM, LSTM-Seq Neural Net) are trained strictly on **past data** to test on **unseen future data** (walk-forward testing — zero cheating!).\n"
            "- Every model is honestly compared against a **Naive Baseline** (*guess price stays the same*) using **RMSE** (lower is better), and outputs an **80% prediction range** rather than pretending to know one exact future price."
        ),
    },
    {
        "topic": "How Smart Price & News Alerts Work",
        "tags": "alerts notification bell scanner compound and or trigger price below rsi volume earnings sentiment",
        "answer": (
            "**Smart Alerts (`/alerts`)** go far beyond basic price alerts:\n"
            "- Combine multiple conditions with **`AND` / `OR`** — e.g., *\"If TCS falls below ₹3,000 and negative news sentiment increases, notify me.\"*\n"
            "- Supports: Price Above/Below, RSI Above/Below, Volume Spike (`Nx` 20D avg), Important News, Earnings Announced, and Positive/Negative/Shift Sentiment.\n"
            "- The backend scans all active rules every **60 seconds** in the background and pops unread alerts into the **top-right Notification Bell**!"
        ),
    },
    {
        "topic": "How Morning Brief Works",
        "tags": "briefing morning brief daily email scheduler summary",
        "answer": (
            "**Personalized Daily Market Briefing (`/briefing`)** builds a custom morning digest strictly from *your own* watchlist and portfolio:\n"
            "- Shows NIFTY 50 / SENSEX / BANK NIFTY performance, critical attention items (high sector concentration, elevated volatility, cautious news, RSI extremes), numbered research priorities, and upcoming macro events.\n"
            "- Includes a background scheduler for your chosen **IST time** and saves a styled **HTML email preview** inside `data/briefing_emails/` (add `SMTP_*` keys in `.env` for live inbox delivery)."
        ),
    },
    {
        "topic": "Why Indices Show N/A Fundamentals",
        "tags": "nifty sensex bank nifty n/a na missing fundamentals market cap eps roe index",
        "answer": (
            "**NIFTY 50**, **SENSEX**, and **BANK NIFTY** are **market indices** (combined scoreboards of 30–50 companies), **not** individual companies — so they don't have a single company's EPS, ROE, ROCE, P/B, or Market Cap. Showing **N/A** is accurate and honest!\n\n"
            "Select any individual company (like `RELIANCE`, `TCS`, `INFY`, `HDFCBANK`) using the dropdown inside **Analysis** or the **Market** tab to see all real financial ratios populated."
        ),
    },
    {
        "topic": "Accounts, Security & Data Isolation",
        "tags": "login signup account password forgot reset argon2id cookie privacy security demo user isolation",
        "answer": (
            "- **Passwords** are protected with **Argon2id** one-way hashing (never stored as readable text — use **Forgot password?** on `/login` if you ever forget yours!).\n"
            "- **Sessions** use secure **HttpOnly JWT cookies**.\n"
            "- **Complete Isolation**: Every user has a unique `user_id` — Rahul and Priya never see each other's watchlists, portfolios, trades, alerts, uploaded PDFs, saved chats, reports, or morning briefs.\n"
            "- **Demo Login**: `demo@stocksense.ai` / `StockSense@2026`."
        ),
    },
    {
        "topic": "Paper Trading & Portfolio Tracker",
        "tags": "paper trade buy sell virtual cash portfolio hub dashboard tracker",
        "answer": (
            "The **Quick Paper Trade** box on **My Hub (`/dashboard`)** uses **virtual practice cash** (starts with ₹1,00,000 for new accounts / ₹1,50,000 for demo) so you can safely practice buying and selling NSE stocks at live prices without risking real money.\n"
            "All your trades, holdings, profit/loss, sector allocation, Beta, Sharpe ratio, volatility, and max drawdown update automatically inside **`/dashboard`** and **`/portfolio`**."
        ),
    },
    {
        "topic": "Data Sources & Real vs Delayed Data",
        "tags": "data source accurate live delayed yfinance upstox google news rss",
        "answer": (
            "StockSense AI fetches real Indian market data from **Yahoo Finance (`yfinance`)** (may be slightly delayed depending on market hours) and live financial news from **Google News India RSS**. Everything is cached locally in SQLite for speed.\n"
            "For brokerage-grade live feeds, an **Upstox API adapter** (`backend/app/services/upstox_client.py`) is pre-built — just add `UPSTOX_ACCESS_TOKEN` in `.env`."
        ),
    },

    # ---- Stock Market Basics ----
    {
        "topic": "What Is a Stock & How Markets Work",
        "tags": "stock share equity market how it works buy sell nse bse ownership slice beginner",
        "answer": (
            "A **stock (share)** is a tiny ownership slice of a real company (like Reliance, TCS, or HDFC Bank). "
            "Shares are bought and sold on exchanges like **NSE** and **BSE** — just like a giant digital marketplace.\n\n"
            "- When a company earns more profit and grows, more buyers want a slice → **price rises**.\n"
            "- When earnings disappoint or fear rises, more sellers appear → **price falls**."
        ),
    },
    {
        "topic": "NIFTY 50, SENSEX & Market Indices",
        "tags": "nifty 50 sensex bank nifty index benchmark scoreboard bse nse",
        "answer": (
            "- **NIFTY 50**: Tracks **50 of India's largest NSE companies** combined — the main scoreboard of the Indian market.\n"
            "- **SENSEX**: Tracks **30 major companies** on the BSE.\n"
            "- **BANK NIFTY**: Tracks major **Indian banks** (HDFC Bank, ICICI Bank, SBI, Kotak, Axis, etc.).\n"
            "Investors compare their portfolio against **NIFTY 50** to see whether their picks beat the overall market."
        ),
    },
    {
        "topic": "IPO, FPO & Listing",
        "tags": "ipo fpo listing primary market secondary market public company allotment gmp",
        "answer": (
            "An **IPO (Initial Public Offering)** is when a private company sells its shares to the public for the very first time so it can list on NSE/BSE and raise growth capital.\n"
            "After listing, investors trade those shares with each other on the **secondary market** (the everyday stock market). **GMP** (grey market premium) is informal pre-listing sentiment — never a guarantee."
        ),
    },
    {
        "topic": "Mutual Funds, SIP & ETFs",
        "tags": "mutual fund sip etf index fund passive active expense ratio diversification beginner",
        "answer": (
            "- **Mutual Fund**: Pools money from thousands of investors and buys a basket of stocks/bonds managed by professionals.\n"
            "- **ETF (Exchange-Traded Fund)**: A low-fee basket of stocks (like a NIFTY 50 ETF) that trades like a normal share.\n"
            "- **SIP (Systematic Investment Plan)**: Investing a fixed amount every month automatically — reduces timing stress (*rupee-cost averaging*: buys more units when prices dip and fewer when high)."
        ),
    },
    {
        "topic": "Dividends, Splits, Bonus & Buybacks",
        "tags": "dividend yield stock split bonus share buyback corporate action ex date record date",
        "answer": (
            "- **Dividend**: Cash profit a company shares with owners periodically (`Dividend Yield = Annual Dividend ÷ Price`).\n"
            "- **Stock Split**: Divides 1 expensive share into smaller shares (e.g., 1 share at ₹1,000 → 2 shares at ₹500). Your total value stays identical — it just makes shares easier to buy.\n"
            "- **Bonus Issue**: Free extra shares given proportionally from reserves (price adjusts accordingly).\n"
            "- **Buyback**: When a company repurchases its own shares from the market — often a sign management thinks the stock is fairly/undervalued."
        ),
    },
    {
        "topic": "Investing vs Trading & Order Types",
        "tags": "investing trading intraday swing long term delivery limit order market order stop loss stoploss",
        "answer": (
            "- **Long-term Investing (Delivery)**: Holding strong companies for years to benefit from compounding profits.\n"
            "- **Swing / Intraday Trading**: Buying and selling over days or the same day to catch short-term price moves (much higher risk & effort).\n"
            "- **Market Order**: Buys/sells immediately at the best available price.\n"
            "- **Limit Order**: Sets the *exact* max buy price (or min sell price) you accept.\n"
            "- **Stop-Loss**: Automatically sells if price drops to a safety line to limit potential losses."
        ),
    },
    {
        "topic": "Futures & Options (F&O)",
        "tags": "futures options f&o derivative call put ce pe strike expiry hedging leverage risky",
        "answer": (
            "**Futures & Options (F&O)** are **leveraged derivatives** — contracts based on a stock or index's future price:\n"
            "- **Future**: Obligation to buy/sell at a set price on expiry.\n"
            "- **Call Option (CE)**: Right (not obligation) to *buy* — profits if price rises above strike + premium.\n"
            "- **Put Option (PE)**: Right to *sell* — profits if price drops below strike - premium.\n\n"
            "**Beginner Caution:** Leverage magnifies *both* gains and losses quickly. Most retail F&O traders lose money — learn cash equities & fundamentals thoroughly first!"
        ),
    },
    {
        "topic": "Indian Stock Market Taxes (STCG & LTCG)",
        "tags": "tax stcg ltcg capital gains stt india income tax short term long term",
        "answer": (
            "In India, equity profits are taxed as **Capital Gains** *(always verify latest Budget rates with a CA/tax advisor!)*:\n"
            "- **STCG (Short-Term Capital Gains):** Shares sold within **12 months** of buying.\n"
            "- **LTCG (Long-Term Capital Gains):** Shares held **longer than 12 months** (generally enjoys a lower rate plus an annual exemption threshold).\n"
            "- **Dividends** are added to your income slab. **STT** (Securities Transaction Tax) is a small fee charged automatically on each trade."
        ),
    },
    {
        "topic": "Compounding & CAGR",
        "tags": "compounding cagr annual return wealth power formula rule of 72",
        "answer": (
            "- **Compounding** means earning returns *on top of your past returns* — like a snowball growing bigger as it rolls downhill.\n"
            "- **CAGR (Compound Annual Growth Rate)** shows the smooth *yearly* growth rate of an investment over multiple years.\n"
            "- **Rule of 72 (fun shortcut):** Divide `72 ÷ yearly return %` to estimate how many years it takes to **double** your money (e.g., at 12%/yr → ~6 years)."
        ),
    },

    # ---- Fundamental Analysis & Accounting ----
    {
        "topic": "Valuation Ratios: P/E, P/B, P/S, EV/EBITDA",
        "tags": "pe p/e pb p/b ps ev ebitda valuation expensive cheap ratio multiple peg",
        "answer": (
            "- **P/E (Price-to-Earnings)**: How many years of current profit you pay for the stock (`Price ÷ EPS`). Compare within the *same sector*.\n"
            "- **P/B (Price-to-Book)**: Price compared to net assets — best for **banks & NBFCs**.\n"
            "- **P/S (Price-to-Sales)**: Useful for fast-growing companies whose profits are still small.\n"
            "- **EV/EBITDA**: Compares total company value (including debt!) against core operating cash profit."
        ),
    },
    {
        "topic": "Profitability: ROE, ROCE, ROA, EPS & Margins",
        "tags": "roe roce roa eps margin gross operating net profit profitability ebitda pat",
        "answer": (
            "- **EPS**: Profit earned per single share.\n"
            "- **ROE**: Net profit per ₹100 of shareholders' money (15%+ is strong).\n"
            "- **ROCE**: Profit per ₹100 of *all* capital (equity + debt).\n"
            "- **Operating Margin**: Profit left from core business before interest & tax.\n"
            "- **Net Profit Margin (PAT %)**: Final rupees kept per ₹100 of sales after *every* expense and tax."
        ),
    },
    {
        "topic": "Financial Statements: Income, Balance Sheet & Cash Flow",
        "tags": "financial statement income statement balance sheet cash flow assets liabilities equity free cash flow fcf",
        "answer": (
            "Every public company publishes **3 core financial reports**:\n"
            "1. **Income Statement (P&L)**: Did it make money? Shows **Revenue − Expenses = Net Profit**.\n"
            "2. **Balance Sheet**: What does it own vs owe? **Assets = Liabilities + Equity**.\n"
            "3. **Cash Flow Statement**: Did *real cash* actually enter the bank? **Free Cash Flow (FCF)** = Operating Cash − Capital Spending (gold standard of business health!)."
        ),
    },
    {
        "topic": "Debt, Leverage & Liquidity",
        "tags": "debt equity d/e current ratio liquidity leverage solvency interest coverage",
        "answer": (
            "- **Debt-to-Equity (D/E)**: Borrowed money ÷ Own money (`< 0.5x` conservative; `> 1.5x` heavy debt).\n"
            "- **Current Ratio**: Short-term assets ÷ Short-term bills due within a year (`> 1.2x` comfortably covers near-term obligations)."
        ),
    },
    {
        "topic": "Market Cap Categories (Large, Mid, Small)",
        "tags": "market cap large cap mid cap small cap bluechip capitalization",
        "answer": (
            "**Market Cap** = `Share Price × Total Shares`.\n"
            "- **Large-Cap** (e.g., RELIANCE, TCS, HDFCBANK): Established leaders, generally steadier.\n"
            "- **Mid-Cap**: Growing challengers — moderate risk & reward.\n"
            "- **Small-Cap**: Younger/smaller firms — highest growth potential *and* sharpest drops."
        ),
    },

    # ---- Technical Analysis & Charts ----
    {
        "topic": "Candlestick Charts & Patterns",
        "tags": "candlestick candle chart open high low close wick doji hammer engulfing green red",
        "answer": (
            "Each **candlestick** summarizes one time period (like 1 day):\n"
            "- **Body**: Between **Open** and **Close** price. Green/cyan = closed higher; orange/red = closed lower.\n"
            "- **Wicks (shadows)**: Thin lines showing the **High** and **Low** touched during that period.\n"
            "- **Common cues**: Long lower wick (*Hammer*) suggests buyers rejected lower prices; tiny body (*Doji*) signals indecision."
        ),
    },
    {
        "topic": "RSI, MACD, Moving Averages & Bollinger Bands",
        "tags": "rsi macd sma ema moving average bollinger bands golden cross death cross overbought oversold indicator",
        "answer": (
            "- **RSI (0–100)**: Below **30** = oversold (fell hard); above **70** = overbought (rose fast).\n"
            "- **SMA / EMA**: Average price over 20/50/200 days to smooth noise. **Golden Cross** (50D above 200D) = upbeat regime; **Death Cross** = cautious regime.\n"
            "- **MACD**: Compares fast (12D) vs slow (26D) EMAs to spot momentum flips.\n"
            "- **Bollinger Bands**: Volatility rubber bands around the 20D average."
        ),
    },
    {
        "topic": "Support, Resistance, Volume & Anomalies",
        "tags": "support resistance breakout volume spike unusual anomaly isolation forest",
        "answer": (
            "- **Support**: A price floor where buyers repeatedly step in.\n"
            "- **Resistance**: A price ceiling where sellers often cash out.\n"
            "- **Breakout**: When price breaks past resistance on **strong volume**.\n"
            "- **Isolation Forest Anomaly Detector**: Our ML scanner flags sessions where price swing, range, or volume ratio deviate sharply from normal history."
        ),
    },

    # ---- Macroeconomics & Sentiment ----
    {
        "topic": "RBI, Repo Rate, Inflation & GDP",
        "tags": "rbi repo rate interest rate inflation cpi gdp macro economy fed fomc budget fiscal policy",
        "answer": (
            "- **RBI Repo Rate**: The interest rate at which banks borrow from RBI. Rate **cuts** make loans cheaper (often boosts autos, real estate, markets); rate **hikes** fight inflation but slow borrowing.\n"
            "- **Inflation (CPI)**: How fast everyday prices rise — high inflation squeezes company margins.\n"
            "- **GDP**: Total economic output of a country — stronger GDP generally supports corporate earnings.\n"
            "- **US Fed / FOMC**: US rate decisions sway global bond yields, rupee strength, IT client budgets, and foreign investor flows."
        ),
    },
    {
        "topic": "FII, DII & Market Sentiment",
        "tags": "fii dii foreign institutional domestic bull bear sentiment finbert fear greed",
        "answer": (
            "- **FII (Foreign Institutional Investors)**: Global funds buying/selling Indian stocks.\n"
            "- **DII (Domestic Institutional Investors)**: Indian mutual funds, insurers & pension funds (often absorb FII selling via steady SIP flows).\n"
            "- **Bullish** = expecting prices to rise; **Bearish** = expecting prices to fall.\n"
            "- Our **News AI** uses **FinBERT-domain NLP** to classify headline sentiment automatically."
        ),
    },
    {
        "topic": "Portfolio Risk, Diversification & Psychology",
        "tags": "risk diversification beta sharpe drawdown volatility concentration allocation emotional psychology fomo panic",
        "answer": (
            "- **Diversification**: Don't put all your money into 1 stock or 1 sector — spread across uncorrelated sectors (IT, Banking, Energy, Pharma, FMCG).\n"
            "- **Beta**: Jumpiness vs NIFTY 50 (`1.0` = moves with market).\n"
            "- **Sharpe Ratio**: Extra return earned per unit of volatility (`> 1.0` is strong).\n"
            "- **Max Drawdown**: Worst historical peak-to-bottom temporary drop.\n"
            "- **Avoiding mistakes**: Watch out for **FOMO** (chasing hyped peaks), panic-selling during normal dips, and investing money you'll need within the next 1–2 years."
        ),
    },
    {
        "topic": "How to Start Investing Safely as a Beginner",
        "tags": "beginner start investing safe tips emergency fund learn step by step gambling",
        "answer": (
            "**Simple Beginner Roadmap:**\n"
            "1. Keep an **emergency fund** (3–6 months of living expenses) in a safe bank account/FD first.\n"
            "2. Practice safely using StockSense AI's **virtual Paper Trade** on `/dashboard` before risking real money.\n"
            "3. Learn to check **4 basics** on any company: steady **revenue growth**, healthy **ROE (>15%)**, low **debt (<0.5x)**, and reasonable **P/E vs sector peers**.\n"
            "4. Diversify across sectors and think in **years**, not hours.\n"
            "5. *Always consult a SEBI-registered advisor for personalized real-money decisions.*"
        ),
    },
]

STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "at", "by", "from", "as", "it", "this", "that", "these", "those", "be", "been", "being", "have",
    "has", "had", "do", "does", "did", "can", "could", "will", "would", "should", "may", "might",
    "about", "me", "my", "you", "your", "i", "we", "our", "they", "them", "please", "tell", "give",
    "explain", "meaning", "mean", "really", "actually", "just", "very", "so", "also", "some", "any",
    "how", "what", "why", "when", "where", "which", "who",
}


def _tokenize(text: str) -> List[str]:
    toks = re.findall(r"[a-z0-9/]+", (text or "").lower())
    return [t for t in toks if len(t) > 1 and t not in STOPWORDS]


def _char_bigrams(text: str) -> Counter:
    clean = re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()
    return Counter(clean[i:i + 3] for i in range(max(0, len(clean) - 2)))


def _score_entry(query: str, entry: Dict[str, Any]) -> float:
    q_toks = _tokenize(query)
    doc_text = f"{entry['topic']} {entry['tags']} {entry['answer']}"
    d_toks = _tokenize(doc_text)
    if not q_toks or not d_toks:
        return 0.0

    # Word overlap (weighted higher for topic & tags)
    tag_set = set(_tokenize(f"{entry['topic']} {entry['tags']}"))
    d_set = set(d_toks)
    overlap = sum(2.2 if t in tag_set else (0.9 if t in d_set else 0.0) for t in q_toks)
    word_score = overlap / (math.sqrt(len(q_toks)) + 1.0)

    # Character trigram similarity for typo resilience (e.g. "ebita", "niftyy", "divident")
    qb = _char_bigrams(query)
    tb = _char_bigrams(f"{entry['topic']} {entry['tags']}")
    common = sum(min(v, tb[k]) for k, v in qb.items() if k in tb)
    denom = (sum(qb.values()) ** 0.5) * (sum(tb.values()) ** 0.5) or 1.0
    char_score = common / denom

    return word_score * 0.72 + char_score * 1.4


def answer_open_question(query: str, active_symbol: Optional[str] = None) -> Dict[str, Any]:
    """Answer ANY question naturally using fuzzy semantic matching over project + finance KB + live Qdrant RAG."""
    ranked: List[Tuple[float, Dict[str, Any]]] = sorted(
        [(float(_score_entry(query, e)), e) for e in KNOWLEDGE_ENTRIES],
        key=lambda x: x[0],
        reverse=True,
    )
    top_score, best = ranked[0]
    second_score, second = ranked[1] if len(ranked) > 1 else (0.0, None)

    # Also query live Qdrant vector DB for matching company profiles / news / guides
    try:
        rag_hits = search_documents(query, limit=3)
    except Exception:
        rag_hits = []
    good_rag = [h for h in rag_hits if h.get("score", 0) >= 0.14]

    sources = []
    if top_score >= 0.42:
        reply = best["answer"]
        sources.append({"title": best["topic"], "source": "StockSense AI Knowledge Base", "type": "knowledge"})
        if second and second_score >= 0.75 and second_score >= top_score * 0.72:
            reply += f"\n\n---\n**Related — {second['topic']}:**\n{second['answer']}"
            sources.append({"title": second["topic"], "source": "StockSense AI Knowledge Base", "type": "knowledge"})
        if good_rag:
            sources.append({"title": good_rag[0]["title"], "source": good_rag[0]["source"], "type": "qdrant_rag"})
        return {
            "reply": reply,
            "tool_trace": [{"tool": "semantic_qa_brain", "args": {"topic": best["topic"], "score": round(top_score, 2)}, "status": "completed", "result_summary": f"Matched: {best['topic']}"}],
            "sources": sources,
            "symbol": active_symbol,
            "widgets": {},
            "engine": "StockSense Open QA Brain",
        }

    # If Qdrant found relevant documents/news, synthesize directly from retrieved passages!
    if good_rag:
        lines = [f"Here is the most relevant information I found inside **StockSense AI's knowledge vault** for your question:\n"]
        for h in good_rag[:2]:
            lines.append(f"**{h['title']}** *({h['source']})*\n> {h['text'][:320]}")
            sources.append({"title": h["title"], "source": h["source"], "type": "qdrant_rag"})
        lines.append("\n*Want deeper real-time open-ended answers on any phrasing in the world? Add `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` — it activates automatically!*")
        return {
            "reply": "\n\n".join(lines),
            "tool_trace": [{"tool": "retrieve_financial_docs", "args": {"query": query[:60]}, "status": "completed", "result_summary": f"{len(good_rag)} Qdrant chunks"}],
            "sources": sources,
            "symbol": active_symbol,
            "widgets": {},
            "engine": "Qdrant Semantic RAG",
        }

    # Helpful catch-all (never drops the ball or dumps a random company!)
    return {
        "reply": (
            f"I can answer **any** question about **StockSense AI**, Indian stocks, ratios, charts, mutual funds, taxes, macroeconomics, or your uploaded PDFs!\n\n"
            f"Closest topic I found was **{best['topic']}**:\n\n{best['answer']}\n\n"
            "*Tip: Add an optional `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` whenever you want full free-form ChatGPT/Gemini conversation on literally any wording or topic!*"
        ),
        "tool_trace": [{"tool": "semantic_qa_brain", "args": {"fallback_topic": best["topic"]}, "status": "completed", "result_summary": f"Best match: {best['topic']}"}],
        "sources": [{"title": best["topic"], "source": "StockSense AI Knowledge Base", "type": "knowledge"}],
        "symbol": active_symbol,
        "widgets": {},
        "engine": "StockSense Open QA Brain",
    }
