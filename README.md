# StockSense AI — AI-Powered Stock Market Research Assistant

**StockSense AI** combines four financial platforms into one unified, data-driven NSE research terminal:
1. **TradingView-style** interactive candlestick charts & technical indicators (`lightweight-charts`)
2. **Screener.in / BCA Research-style** financial statements, ratios & factor scoring
3. **FinBERT + SentimentIQ-style** financial news analyzer, NER & macroeconomic event tracker
4. **ChatGPT / FinAI-style** tool-calling AI research agent grounded in **Qdrant RAG**
5. **Walk-Forward ML Prediction Engine** (Linear Regression, SVR, Random Forest, XGBoost, LightGBM & Sequential Neural Net)
6. **Head-to-Head Stock Comparison Engine** with mirrored butterfly bars & peer matrix
7. **FinSight Portfolio Tracker & Risk Analytics** (Watchlists, Holdings, Beta, Sharpe, Max Drawdown, Sector Concentration, Smart Alerts)
8. **Institutional Equity Research Reports** exported as publication-ready PDFs with embedded Matplotlib charts
9. **Natural Language Stock Screener** & **Unusual Market Activity Detector** (Isolation Forest)

Everything runs and stores all caches, databases, vector storage, virtual environments, and dependencies **strictly inside `d:\Stock_researcher`**.

---

## Quick Start (Windows)

```powershell
cd d:\Stock_researcher
.\start.ps1
```

Or run manually in two terminals:

**Backend (FastAPI — http://127.0.0.1:8000/docs)**
```powershell
cd d:\Stock_researcher\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Frontend (React + Vite — http://localhost:5173)**
```powershell
cd d:\Stock_researcher\frontend
npm run dev
```

**Demo Account (Pre-seeded Watchlist, Portfolio & Smart Alerts)**
- Email: `demo@stocksense.ai`
- Password: `StockSense@2026`
- Or click **Sign In** / **One-Click Demo Sign In** directly in the UI.

---

## Project Structure

```text
d:\Stock_researcher\
├── backend\
│   ├── .venv\                   # Isolated Python environment
│   ├── app\
│   │   ├── main.py              # FastAPI entrypoint
│   │   ├── config.py            # Workspace-scoped paths & stock universe
│   │   ├── database.py          # SQLAlchemy (SQLite local / PostgreSQL via DATABASE_URL)
│   │   ├── models.py            # 12+ structured relational tables
│   │   ├── auth.py              # JWT & bcrypt authentication
│   │   ├── routers\             # 8 modular REST API routers
│   │   └── services\            # Market data, indicators, ML, NLP, Qdrant RAG, AI Agent, PDF
│   ├── scripts\
│   │   ├── seed_data.py         # Real NSE yfinance + Google News RSS + Qdrant seeding
│   │   └── download_finbert.py  # Optional ProsusAI/finbert cache inside .cache\huggingface
│   └── tests\test_api.py        # End-to-end pytest verification suite
├── frontend\
│   └── src\
│       ├── components\          # Layout (ticker tape), CandlestickChart, GaugeRing, RadarHealth, Sparkline
│       └── pages\               # Dashboard, Analysis, News, Predictions, Chatbot, Compare, Portfolio, Reports, Screener
├── data\                        # SQLite DB, Qdrant local vector store, generated PDF reports
├── .cache\                      # Redirected pip, npm, huggingface & matplotlib caches
├── docker-compose.yml           # Full Docker stack (PostgreSQL + Redis + Qdrant + Backend + Frontend)
└── start.ps1                    # One-click Windows launcher
```

## Optional API Keys (`.env`)
Copy `.env.example` to `.env` to optionally enable:
- `UPSTOX_ACCESS_TOKEN` — Activates the built-in Upstox API v2 adapter (`backend/app/services/upstox_client.py`)
- `OPENAI_API_KEY` or `GEMINI_API_KEY` — Routes the AI Agent's final synthesis through GPT/Gemini
- `DATABASE_URL` — Switch seamlessly from local SQLite to PostgreSQL
- `USE_HF_FINBERT=true` — Enables Hugging Face `ProsusAI/finbert` after running `backend/scripts/download_finbert.py`

## Running Tests

```powershell
cd d:\Stock_researcher\backend
.\.venv\Scripts\pytest.exe -v
```

> **Disclaimer:** StockSense AI is built for educational and informational research only. ML forecasts and AI-generated analyses do not constitute SEBI-registered investment advice.
