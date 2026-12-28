# StockSense AI — Complete Beginner's Guide & Project Report

> **Welcome!** You don't need to know anything about the stock market or AI to understand this guide. Every single term, screen, chart, and algorithm in **StockSense AI** is explained from scratch using everyday examples.

---

## 1. What Is StockSense AI? (The Big Picture)

Imagine you are thinking about buying a small slice of a big Indian company — like **Reliance Industries**, **TCS**, or **HDFC Bank**.

Normally, a beginner has to open **4 or 5 confusing websites**:
- One website to see the stock price graph
- Another website for the company's yearly profits and debt
- A third website for news articles
- A fourth app to track what you own
- And ChatGPT to ask *"wait, what do all these numbers even mean?"*

**StockSense AI puts all of them inside one clean, smart website** — and gives you an AI helper that explains everything in plain English.

### Important Golden Rule
> [!IMPORTANT]
> StockSense AI is a **research and learning assistant**, **not** a fortune teller and **not** a financial advisor. It organizes real numbers, spots patterns, and explains pros and cons so **you** can learn and make smarter decisions yourself.

---

## 2. How Everything Fits Together

Here is how your website works behind the scenes:

```mermaid
flowchart TD
    A["You (Web Browser)"] --> B["React Frontend (17 Screens)"]
    B --> C["FastAPI Backend (Brain & Rules)"]
    C --> D["Real Market Data (Yahoo Finance + Google News RSS)"]
    C --> E["SQLite Database (Stocks, Users, Watchlists, Portfolios)"]
    C --> F["Qdrant Vector Database (Smart Document Memory / RAG)"]
    C --> G["ML Models (Price Forecasts & Unusual Activity)"]
    C --> H["AI Agents (Copilot, Chat, Debate Room, Morning Brief)"]
```

- **Frontend (`frontend/`)**: Everything you see and click on screen (colors, charts, buttons, forms).
- **Backend (`backend/`)**: The invisible worker that fetches real stock numbers, calculates math, runs AI/ML, protects user accounts, and generates PDF reports.
- **SQLite Database (`data/stocksense.db`)**: Like a giant organized Excel workbook that remembers all stock prices, news articles, user accounts, watchlists, portfolios, alerts, and reports. (Also supports **PostgreSQL** via `docker-compose.yml` for large production use.)
- **Qdrant Vector Database (`data/qdrant_storage/`)**: A smart memory bank that lets AI search *by meaning* inside company profiles, news articles, and PDFs you upload.
- **Strict Folder Isolation**: Everything — Python packages, Node packages, caches, databases, uploaded PDFs, generated reports, and email previews — lives strictly inside `d:\Stock_researcher`.

---

## 3. Stock Market Jargon — Decoded in Plain English

If you have never studied stocks, this cheat sheet unlocks the entire app in 2 minutes:

### A. The Basics
| Term | Everyday Meaning |
|---|---|
| **Stock / Share** | A tiny ownership slice of a company. If a company earns more money and grows, more people usually want its slice, so its price rises. |
| **NSE / BSE** | India's two main stock marketplaces (like giant online shops where shares are bought and sold). Our app focuses on **NSE** (National Stock Exchange). |
| **Ticker Symbol** | A short nickname for a company. `RELIANCE.NS` = Reliance Industries on NSE. `TCS.NS` = Tata Consultancy Services. |
| **NIFTY 50** | The scoreboard for India's **50 biggest companies** combined. When NIFTY goes up, the Indian stock market generally had a good day. |
| **SENSEX** | Similar scoreboard for **30 major companies** on BSE. |
| **BANK NIFTY** | Scoreboard just for major **Indian banks** (HDFC Bank, ICICI Bank, SBI, etc.). |
| **Volume** | How many shares changed hands that day. Sudden huge volume = something big is happening! |
| **Candlestick Chart** | Each vertical bar shows 4 prices for a day: where the price started (**Open**), ended (**Close**), highest point (**High**), and lowest point (**Low**). Cyan/green = closed higher than it opened; orange/red = closed lower. |

### B. Fundamental Analysis ("Is this business healthy?")
Think of this like inspecting a **restaurant's actual business** before becoming a partner:

| Term | Everyday Meaning |
|---|---|
| **Market Cap** | Total price tag of buying the *entire* company (Share Price × Total Shares). |
| **EPS (Earnings Per Share)** | How much profit the company earned *per single slice* of ownership. Higher is generally better. |
| **P/E Ratio (Price-to-Earnings)** | How many years of current profit you are paying to buy the stock. Low P/E = cheaper; high P/E = investors expect fast future growth (or it's expensive). |
| **P/B Ratio (Price-to-Book)** | Price compared to the company's actual net assets (cash, buildings, minus debts). Super useful for banks. |
| **ROE (Return on Equity)** | Out of every ₹100 shareholders put in, how much profit does the company generate in a year? (e.g., TCS has ~45% ROE — very efficient!) |
| **ROCE** | Same idea as ROE, but also counts borrowed money. Measures how smartly management uses *all* capital. |
| **Debt-to-Equity (D/E)** | How much money the company owes compared to what it owns. `0.1` = very little debt (safe); `2.0+` = heavy borrowing (riskier when interest rates rise). |
| **Revenue Growth** | How fast total sales are growing compared to last year. |
| **Net Profit Margin** | Out of every ₹100 of sales, how many rupees stay as actual profit after paying *every* bill and tax. |
| **Dividend Yield** | Bonus cash the company pays shareholders each year just for holding the stock (like interest on a bank account). |

### C. Technical Analysis ("What is the price chart doing?")
Think of this like reading **weather patterns** on the price graph:

| Term | Everyday Meaning |
|---|---|
| **SMA (20 / 50 / 200)** | Simple Moving Average — smooths out zig-zags by averaging the last 20, 50, or 200 days' prices so you can see the real direction. |
| **EMA (12 / 26)** | Like SMA, but pays more attention to *recent* days so it reacts faster. |
| **RSI (0 to 100)** | Speedometer for price excitement. Below **30** = "oversold" (fell hard, might bounce); above **70** = "overbought" (rose fast, might cool down). |
| **MACD** | Compares short-term momentum vs medium-term momentum to spot when a trend might be flipping up or down. |
| **Bollinger Bands** | An upper and lower "rubber band" around the price showing its normal wiggle room. |
| **Golden Cross / Death Cross** | When the 50-day average climbs *above* the 200-day average = **Golden Cross** (long-term upbeat trend). Below = **Death Cross** (cautious trend). |
| **Support & Resistance** | **Support** = a floor price where buyers often step in. **Resistance** = a ceiling price where sellers often cash out. |
| **Volatility** | How wildly the price bounces up and down. High volatility = bumpier ride. |

### D. Portfolio Risk Terms ("How risky is my collection of stocks?")
| Term | Everyday Meaning |
|---|---|
| **Beta (β)** | How jumpy your portfolio is compared to NIFTY 50. `1.0` = moves with market; `1.5` = 50% wilder swings; `0.7` = calmer. |
| **Max Drawdown** | The worst drop from a peak to a bottom in the last year (e.g., `-12%` means at worst you temporarily sat 12% below your highest balance). |
| **Sharpe Ratio** | "Bang for your stress." Measures how much extra return you earned compared to a safe 6.5% interest rate for the bumpiness you endured. Higher is better! |
| **Sector Concentration** | Putting too many eggs in one basket (e.g., if 45% of your money is in Banking stocks, one bad banking news cycle hits you hard). |

---

## 4. Tour of Every Single Screen in StockSense AI (All 17 Routes)

### 1. Live Market Dashboard (`/`)
*Your homepage — like a sleek pilot cockpit for the Indian stock market.*
- **Live Scrolling Ticker Tape** across the top showing NSE stocks moving green/red.
- **NIFTY 50, SENSEX, BANK NIFTY** scorecards with mini trend graphs.
- **Left Watchlist**: All **24 seeded Indian companies** with quick search/filter.
- **Center Candlestick Chart**: Switch between `1D`, `1W`, `1M`, `6M`, `1Y`, `5Y`, Candles vs Area, and overlay `SMA 20/50`.
- **Right Panel**: Market Cap, EPS, **Company Health Radar** (6-axis spider chart), Volatility/RSI bars, and Top Gainers & Losers.
- **Bottom Cards**: Real-time AI news snippets tagged **Bullish**, **Neutral**, or **Bearish**.

### 2. AI Stock Analysis (`/analysis`)
*Deep medical checkup for any single company.*
- Three circular score rings comparing the company to its **own sector** and the **whole NSE universe**.
- **AI Explanation Box**: Writes a plain-English summary strictly from real calculated numbers (never invents facts).
- **4 Tabs**:
  1. **Factor Breakdown**: Side-by-side table showing Company vs Sector vs Universe with colored progress bars.
  2. **Technical Indicators & Levels**: RSI chart, MACD histogram, Support/Resistance & Golden/Death Cross signals.
  3. **Financial Statements & Quarterly Analyzer**: Annual revenue/profit/cash flow bar chart + QoQ/YoY highlights.
  4. **Unusual Activity Detector (Isolation Forest ML)**: Automatically spots abnormal trading days with huge volume spikes or wild price swings.

### 3. AI Financial News & Macro Events (`/news`)
*Reads the news so you don't have to — and tells you the mood.*
- Fetches real financial news from **Google News India RSS**.
- Labels every headline **Positive**, **Neutral**, or **Negative** with a confidence percentage.
- Writes a concise **AI Summary**, detects the **event type** (Earnings, M&A, Regulatory, Dividend, Macro), and pulls out `@entities` and `#tags`.
- Shows a **Sentiment Donut Chart** + **Economic Events Analyzer** (RBI Policy, Inflation/CPI, Earnings Season, US Fed, GDP, Union Budget) showing which sectors each event affects.

### 4. AI Stock Prediction Engine (`/forecast`)
*Real Machine Learning models trying to estimate near-term price scenarios — honestly benchmarked!*
- Trains **6 ML models** using strict **walk-forward testing** (it only learns from the *past* to predict the *future* — zero cheating / data leakage):
  - **Linear Regression** (simple straight-line baseline)
  - **SVM / SVR** (finds curved boundaries)
  - **Random Forest** (committee of 120 decision trees)
  - **XGBoost** & **LightGBM** (powerful competition-grade boosting models)
  - **LSTM-Seq Neural Net** (looks at sequences of recent days together)
- Compares every model against a **Naive Baseline** ("guess tomorrow = today") in a clear RMSE Leaderboard so you see honestly whether ML actually helped!
- Shows an **80% prediction interval** (a realistic range, not a fake single-number promise!) and **Top Feature Importances** showing which indicators mattered most.

### 5. AI Stock Research Copilot (`/copilot`)
*Your smart 3-pane assistant that understands the **entire** app — AND reads your uploaded PDFs!*
- **Left Pane (Document Vault)**: Upload any **`.pdf`, `.txt`, `.md`, or `.csv`** annual report, quarterly filing, or transcript. It extracts the text using `pypdf`, splits it into searchable chunks, and stores them *privately* under your `user_id` in **Qdrant**.
- **Center Pane**: Shows the uploaded document text, synchronized candlestick chart, key stats, and watchlist table.
- **Right Pane (Copilot Chat)**: You can ask app-wide questions like:
  - *"Find five fundamentally strong IT companies."* → Ranks IT stocks in a table.
  - *"Compare my portfolio with NIFTY 50."* → Shows your 1M/3M/6M return, Alpha, Beta & Sharpe vs NIFTY 50.
  - *"Which stocks in my watchlist have unusual trading volume?"* → Runs Isolation Forest on your watched stocks.
  - *"Explain why this stock has fallen recently."* → Breaks down drawdown, RSI, negative news & anomalies.
  - *"Generate a detailed report on my selected companies."* → Builds a downloadable PDF right inside the chat!
  - Or attach an uploaded PDF and ask questions → extracts a **Financial Metric → Value → Exact Sentence from Document** table!
- Click **Step-by-step reasoning** on any reply to see the exact backend tools Copilot called and how many milliseconds each took.

### 6. FinAI Research Agent Chat (`/chat`)
*Focused conversational research split-view.*
- Left side: live chart + 3 circular gauges (**Volume**, **Volatility**, **RSI**).
- Right side: tool-calling AI agent showing green `✓ tool_name()` execution badges and **Qdrant RAG** source tags. Answers both company questions and beginner educational questions like *"What does an RSI of 35 indicate?"* or *"Explain the difference between P/E and P/B ratios."*

### 7. AI Bullish vs Bearish Debate Room (`/debate`)
*Two AI lawyers argue over a stock — and a third AI Judge checks the facts!*
- **Bull Researcher** (green/cyan): Presents the strongest reasons the stock might go **up**, with a star-rated **Research Report Card** (`Growth Metrics`, `Sentiment Analysis`).
- **Bear Researcher** (orange/red): Presents the strongest reasons the stock might go **down**, with a star-rated **Research Report Card** (`Risk Factors`, `Macro Headwinds`).
- **Round 2 Cross-Examination**: Each agent directly attacks the other's strongest point.
- **Research Manager / Judge Agent** (center cyan): Checks **every claim** against actual cached numbers, labels claims as **Verified** vs **Caveated / Speculative**, renders a **Bull vs Bear Balance Meter**, shows a **6-node LangGraph execution trace**, and writes a balanced conclusion.

### 8. Stock Comparison Engine (`/compare`)
*Put two companies head-to-head like a sports stat sheet.*
- Quick presets (`TCS vs INFY`, `HDFC vs ICICI`, `RELIANCE vs ADANI`) and `1Y / 3Y / 5Y` toggle.
- **Mirrored Butterfly Bar Chart**: Green highlights the winner on each metric (EPS, P/E, P/B, ROE, ROCE, Revenue Growth, Net Margin, D/E, Period Return).
- Overlaid relative return chart, AI takeaways, and a full **Sector Peer Matrix** table.

### 9. Personalized Daily Market Briefing (`/briefing`)
*Your custom morning newspaper — generated just for **your** watchlist & portfolio.*
- Greets you by name with a 1-line summary of the market mood (`NIFTY 50`, `SENSEX`, `BANK NIFTY`).
- **Critical · Needs Attention** cards (orange left accent) for real issues *in your own account* (e.g., high sector concentration, elevated-volatility holdings, cautious news, RSI extremes).
- **Priority · Today's Research Priorities** numbered action checklist.
- **Today's Research Highlights** + upcoming macro event teaser.
- **Background Scheduler & Email**: Checks every minute at your preferred IST time, saves a styled HTML email preview inside `data/briefing_emails/` (and emails your real inbox automatically once SMTP credentials are added to `.env`).

### 10. Smart Price & News Alerts (`/alerts` + Navbar Bell Popup)
*A smart watchdog that monitors **combinations** of price, technicals & news!*
- Supports **single rules** OR **compound `AND` / `OR` rules** — for example:
  > *"If TCS falls below ₹3,000 and negative news sentiment increases, notify me."*
- Type it in plain English → **Parse into Rule** auto-builds the conditions!
- Monitors: **Price Above/Below**, **RSI Above/Below**, **Volume Spike**, **Important News**, **Financial Results Announced**, and **Positive/Negative/Shift Sentiment**.
- Evaluates automatically every **60 seconds** in the background (or click **Scan All Rules Now**).
- The **Bell Icon** in the top-right navbar shows a red unread badge and opens a sleek floating popup with **Read all**, **Clear**, and click-through cards!

### 11. Portfolio Tracker & Risk Analytics (`/portfolio`)
*Track your real or practice investments — and spot hidden risks.*
- Manually add or delete holdings (stock, quantity, buy price, date).
- Calculates total invested, current value, profit/loss (`₹` and `%`), daily change, **sector allocation donut**, and **historical performance curve**.
- Computes **Volatility, Beta vs NIFTY 50, Max Drawdown, Sharpe Ratio**, and **Sector Concentration Risk** with plain-English AI warnings.

### 12. AI Research Reports (`/reports`)
*One-click professional PDF reports — like something from a Wall Street analyst.*
- Click **Generate Report** for any NSE company.
- Preview cleanly on screen or click **Download PDF** (built with **ReportLab + Matplotlib** charts):
  - Institutional blue header banner
  - Closing Price, Share Volume & Relative Return vs NIFTY 50 charts
  - Company Overview, Fundamentals, Technicals, News Sentiment, Risks, Peer Comparison, ML Forecast, Conclusion, Data Sources & Disclaimer.

### 13. Natural Language Stock Screener (`/screener`)
*Filter all 24 NSE stocks by typing plain English.*
- Example: *"IT companies with ROE above 20% and low debt"* → instantly translates into `Sector == IT`, `ROE >= 20`, `D/E <= 0.5` and returns matching companies in a clickable table.

### 14–17. Complete Multi-User Account System
- **Sign Up (`/signup`)**: Full Name, Email, Password with live strength meter, Confirm Password, Terms checkbox.
- **Log In (`/login`)**: Show/hide password, **Remember me (30 days)** toggle, inline **Forgot password → Reset password** flow, and **Quick Demo Account** button.
- **Personal Dashboard / My Hub (`/dashboard`)**: Your private Nexus Trading-style workspace showing *only your* Portfolio, Holdings, **Quick Paper Trade (Buy/Sell practice money)**, Watchlist, Recently Viewed Stocks, Saved AI Chats, Saved Research Reports & Alerts.
- **Profile & Settings (`/profile`)**: Upload a profile picture, edit personal details & account preferences, change password, view account creation date, or permanently delete your account (cascade-deletes all your private data).

---

## 5. How Your Data & Privacy Are Protected

```mermaid
sequenceDiagram
    participant U as "User (Rahul / Priya)"
    participant F as "React Frontend"
    participant B as "FastAPI Backend"
    participant DB as "SQLite / Qdrant DB"
    U->>F: "Logs in with email + password"
    F->>B: "POST /auth/login"
    B->>B: "Verifies Argon2id password hash + Rate Limit check"
    B-->>F: "Sets HttpOnly JWT Cookie (identifies user_id)"
    F->>B: "Requests Watchlist / Portfolio / Docs / Brief"
    B->>DB: "SELECT ... WHERE user_id = verified_jwt_user_id"
    DB-->>B: "Returns ONLY that user's records"
```

- **Argon2id Encryption**: Passwords are never stored as readable text — they are scrambled using the industry-standard Argon2id algorithm.
- **HttpOnly Cookies**: Login tokens are tucked safely inside browser-managed cookies so scripts cannot steal them.
- **Strict `user_id` Isolation**: The backend **never** trusts a user ID sent by the browser. Every single user's watchlist, portfolio, paper trades, alerts, notifications, uploaded PDFs (inside Qdrant `owner_scope`), AI chats, reports, recently viewed stocks, and daily morning briefs are strictly separated. If Rahul tries to access Priya's document or report, the server blocks it (`403`/`404`).

---

## 6. Real Data Currently Seeded Inside Your App

Your database (`data/stocksense.db`) and vector store (`data/qdrant_storage/`) currently contain:
- **3 Indian Market Indices**: `NIFTY 50`, `SENSEX`, `BANK NIFTY`
- **24 Major NSE Stocks** *(with 5 years of daily prices, technical indicators & financial statements)*: `RELIANCE`, `TCS`, `INFY`, `HDFCBANK`, `ICICIBANK`, `SBIN`, `BHARTIARTL`, `ITC`, `LT`, `WIPRO`, `HCLTECH`, `AXISBANK`, `KOTAKBANK`, `BAJFINANCE`, `MARUTI`, `TMPV`, `SUNPHARMA`, `HINDUNILVR`, `ADANIENT`, `TITAN`, `NTPC`, `POWERGRID`, `M&M`, `ETERNAL`
- **48 Real Financial News Articles** from Google News India RSS + sentiment scores & entities
- **6 Macroeconomic Events** (RBI MPC, CPI Inflation, Earnings, US Fed, GDP, Union Budget)
- **142+ Embedded Qdrant RAG Chunks** ready for instant semantic search
- **Demo Account**: `demo@stocksense.ai` / `StockSense@2026`

> [!NOTE]
> Free Yahoo Finance data (`yfinance`) can be slightly delayed or occasionally miss a niche ratio. For real-time brokerage data, you can plug in an optional **Upstox API** token in `.env` — the adapter (`backend/app/services/upstox_client.py`) is already built!

---

## 7. Optional Upgrades (Already Pre-Wired in `.env.example`)

The app works **100% free and locally** out of the box. Later, you can optionally copy [.env.example](file:///d:/Stock_researcher/.env.example) to `.env` to unlock:
- `OPENAI_API_KEY` or `GEMINI_API_KEY` — switches AI text summaries/verdicts to GPT or Gemini.
- `UPSTOX_ACCESS_TOKEN` — enables live Upstox market data & fundamentals.
- `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` — emails your Daily Morning Brief straight to your real inbox.
- `DATABASE_URL` — switches from local SQLite to **PostgreSQL** (with Docker via [docker-compose.yml](file:///d:/Stock_researcher/docker-compose.yml)).
- `USE_HF_FINBERT=true` — uses the full Hugging Face `ProsusAI/finbert` neural network after running [download_finbert.py](file:///d:/Stock_researcher/backend/scripts/download_finbert.py).

---

## 8. How to Run, Refresh & Test Anytime

- **One-click start:** Double-click or run `.\start.ps1` inside `d:\Stock_researcher`
- **Open the app:** http://127.0.0.1:5173 (API docs: http://127.0.0.1:8000/docs)
- **Refresh latest stock prices & news:**
  ```powershell
  cd d:\Stock_researcher\backend
  .\.venv\Scripts\python.exe scripts\seed_data.py
  ```
- **Run all 15 automated verification tests:**
  ```powershell
  cd d:\Stock_researcher\backend
  .\.venv\Scripts\pytest.exe -v
  ```

---

## 9. Honest Limitations to Keep in Mind
- **No AI can predict the stock market with certainty.** Unexpected news, global events, or company surprises move prices immediately. Treat ML forecasts and AI debates as *research inputs*, not guarantees.
- **Paper trading only.** The Quick Buy/Sell box on `/dashboard` uses virtual cash to help you practice safely — it does **not** place real money orders.
- **Educational tool.** Always consult a **SEBI-registered investment advisor** before investing real money.
