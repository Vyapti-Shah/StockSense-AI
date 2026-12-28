from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, Text, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    first_name = Column(String(80), default="")
    last_name = Column(String(80), default="")
    company = Column(String(150), default="")
    phone = Column(String(40), default="")
    address = Column(String(255), default="")
    country = Column(String(80), default="India")
    city = Column(String(80), default="")
    state = Column(String(80), default="")
    zip_code = Column(String(24), default="")
    avatar_url = Column(Text, default="")
    email_verified = Column(Boolean, default=True)
    terms_accepted = Column(Boolean, default=True)
    preferences_json = Column(Text, default='{"default_exchange":"NSE","risk_profile":"Moderate","email_alerts":true,"chart_mode":"candlestick"}')
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    watchlists = relationship("Watchlist", back_populates="user", cascade="all, delete-orphan")
    portfolios = relationship("Portfolio", back_populates="user", cascade="all, delete-orphan")
    price_alerts = relationship("PriceAlert", back_populates="user", cascade="all, delete-orphan")
    recently_viewed = relationship("RecentlyViewedStock", back_populates="user", cascade="all, delete-orphan")
    chat_conversations = relationship("ChatConversation", back_populates="user", cascade="all, delete-orphan")
    transactions = relationship("PortfolioTransaction", back_populates="user", cascade="all, delete-orphan")
    reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")
    research_reports = relationship("ResearchReport", back_populates="user", cascade="all, delete-orphan")
    daily_briefings = relationship("DailyBriefing", back_populates="user", cascade="all, delete-orphan")
    debates = relationship("DebateRecord", back_populates="user", cascade="all, delete-orphan")
    uploaded_documents = relationship("UploadedDocument", back_populates="user", cascade="all, delete-orphan")
    alert_notifications = relationship("AlertNotification", back_populates="user", cascade="all, delete-orphan")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(32), unique=True, index=True, nullable=False)
    short_symbol = Column(String(24), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    sector = Column(String(100), index=True, default="Diversified")
    industry = Column(String(150), default="General")
    exchange = Column(String(20), default="NSE")
    currency = Column(String(10), default="INR")
    description = Column(Text, default="")
    website = Column(String(255), default="")
    employees = Column(Integer, nullable=True)

    # Latest cached snapshot
    last_price = Column(Float, nullable=True)
    prev_close = Column(Float, nullable=True)
    day_change = Column(Float, nullable=True)
    day_change_pct = Column(Float, nullable=True)
    open_price = Column(Float, nullable=True)
    day_high = Column(Float, nullable=True)
    day_low = Column(Float, nullable=True)
    volume = Column(Float, nullable=True)
    avg_volume = Column(Float, nullable=True)
    market_cap = Column(Float, nullable=True)
    week_52_high = Column(Float, nullable=True)
    week_52_low = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)
    dividend_yield = Column(Float, nullable=True)

    # Fundamentals cache
    pe_ratio = Column(Float, nullable=True)
    forward_pe = Column(Float, nullable=True)
    pb_ratio = Column(Float, nullable=True)
    ps_ratio = Column(Float, nullable=True)
    eps = Column(Float, nullable=True)
    roe = Column(Float, nullable=True)
    roce = Column(Float, nullable=True)
    debt_to_equity = Column(Float, nullable=True)
    revenue_growth = Column(Float, nullable=True)
    earnings_growth = Column(Float, nullable=True)
    net_profit_margin = Column(Float, nullable=True)
    operating_margin = Column(Float, nullable=True)
    current_ratio = Column(Float, nullable=True)
    ev_to_ebitda = Column(Float, nullable=True)
    free_cash_flow = Column(Float, nullable=True)
    total_revenue = Column(Float, nullable=True)
    net_income = Column(Float, nullable=True)
    total_debt = Column(Float, nullable=True)
    total_cash = Column(Float, nullable=True)

    data_source = Column(String(64), default="yfinance")
    updated_at = Column(DateTime, default=datetime.utcnow)

    prices = relationship("StockPrice", back_populates="company", cascade="all, delete-orphan")
    financials = relationship("FinancialStatement", back_populates="company", cascade="all, delete-orphan")
    indicators = relationship("StockIndicator", back_populates="company", cascade="all, delete-orphan")


class StockPrice(Base):
    __tablename__ = "stock_prices"
    __table_args__ = (
        UniqueConstraint("company_id", "date", name="uq_company_price_date"),
        Index("ix_stock_prices_symbol_date", "symbol", "date"),
    )

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), nullable=False)
    date = Column(Date, nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    adj_close = Column(Float, nullable=True)
    volume = Column(Float, default=0.0)

    company = relationship("Company", back_populates="prices")


class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    __table_args__ = (
        UniqueConstraint("company_id", "period_type", "period_end", name="uq_company_fin_period"),
    )

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    period_type = Column(String(16), nullable=False)  # annual / quarterly
    period_end = Column(Date, nullable=False)
    revenue = Column(Float, nullable=True)
    operating_income = Column(Float, nullable=True)
    ebitda = Column(Float, nullable=True)
    net_income = Column(Float, nullable=True)
    eps = Column(Float, nullable=True)
    total_assets = Column(Float, nullable=True)
    total_liabilities = Column(Float, nullable=True)
    total_equity = Column(Float, nullable=True)
    total_debt = Column(Float, nullable=True)
    cash_and_equivalents = Column(Float, nullable=True)
    operating_cash_flow = Column(Float, nullable=True)
    free_cash_flow = Column(Float, nullable=True)

    company = relationship("Company", back_populates="financials")


class StockIndicator(Base):
    __tablename__ = "stock_indicators"
    __table_args__ = (
        UniqueConstraint("company_id", "date", name="uq_company_ind_date"),
    )

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    date = Column(Date, nullable=False)
    rsi_14 = Column(Float, nullable=True)
    macd = Column(Float, nullable=True)
    macd_signal = Column(Float, nullable=True)
    macd_hist = Column(Float, nullable=True)
    sma_20 = Column(Float, nullable=True)
    sma_50 = Column(Float, nullable=True)
    sma_200 = Column(Float, nullable=True)
    ema_12 = Column(Float, nullable=True)
    ema_26 = Column(Float, nullable=True)
    bb_upper = Column(Float, nullable=True)
    bb_middle = Column(Float, nullable=True)
    bb_lower = Column(Float, nullable=True)
    volatility_20d = Column(Float, nullable=True)

    company = relationship("Company", back_populates="indicators")


class NewsArticle(Base):
    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(32), index=True, nullable=True)  # NULL or 'MARKET' for broad market news
    title = Column(String(500), nullable=False)
    summary = Column(Text, default="")
    ai_summary = Column(Text, default="")
    source = Column(String(120), default="Market Feed")
    url = Column(String(1000), unique=True, nullable=False)
    published_at = Column(DateTime, index=True, default=datetime.utcnow)
    event_type = Column(String(64), default="General")
    entities_json = Column(Text, default="[]")
    tags_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)

    sentiment = relationship("NewsSentiment", back_populates="article", uselist=False, cascade="all, delete-orphan")


class NewsSentiment(Base):
    __tablename__ = "news_sentiment"

    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), unique=True, nullable=False)
    label = Column(String(20), nullable=False)  # Positive, Neutral, Negative
    score = Column(Float, nullable=False)       # -1.0 to 1.0
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    model_name = Column(String(80), default="FinBERT-Domain-Lexicon-v2")
    market_relevance = Column(Text, default="")
    analyzed_at = Column(DateTime, default=datetime.utcnow)

    article = relationship("NewsArticle", back_populates="sentiment")


class EconomicEvent(Base):
    __tablename__ = "economic_events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(64), nullable=False)  # RBI Policy, Inflation, GDP, Earnings, Global Rates
    event_date = Column(Date, index=True, nullable=False)
    impact = Column(String(24), default="High")    # High, Medium, Low
    summary = Column(Text, default="")
    affected_sectors_json = Column(Text, default="[]")
    source = Column(String(100), default="Macro Calendar")


class Watchlist(Base):
    __tablename__ = "watchlists"
    __table_args__ = (
        UniqueConstraint("user_id", "symbol", name="uq_user_watchlist_symbol"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    notes = Column(String(255), default="")
    added_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="watchlists")


class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(120), default="Primary Equity Portfolio")
    cash_balance = Column(Float, default=150000.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="portfolios")
    holdings = relationship("PortfolioHolding", back_populates="portfolio", cascade="all, delete-orphan")


class PortfolioHolding(Base):
    __tablename__ = "portfolio_holdings"

    id = Column(Integer, primary_key=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    quantity = Column(Float, nullable=False)
    purchase_price = Column(Float, nullable=False)
    purchase_date = Column(Date, nullable=False)
    notes = Column(String(255), default="")

    portfolio = relationship("Portfolio", back_populates="holdings")


class PriceAlert(Base):
    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    alert_type = Column(String(40), nullable=False)  # PRICE_ABOVE, PRICE_BELOW, RSI_ABOVE, RSI_BELOW, VOLUME_SPIKE, IMPORTANT_NEWS, EARNINGS_ANNOUNCED, SENTIMENT_SHIFT, COMPOUND
    threshold = Column(Float, nullable=False)
    logic_op = Column(String(8), default="AND")      # AND / OR for compound rules
    conditions_json = Column(Text, default="[]")     # List of {type, threshold, label}
    last_result_json = Column(Text, default="[]")    # Live evaluation breakdown
    last_evaluated_at = Column(DateTime, nullable=True)
    message = Column(String(255), default="")
    is_active = Column(Boolean, default=True)
    triggered = Column(Boolean, default=False)
    triggered_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="price_alerts")
    notifications = relationship("AlertNotification", back_populates="alert", cascade="all, delete-orphan")


class AlertNotification(Base):
    __tablename__ = "alert_notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    alert_id = Column(Integer, ForeignKey("price_alerts.id", ondelete="CASCADE"), nullable=True)
    symbol = Column(String(32), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    summary = Column(Text, default="")
    metric_badge = Column(String(120), default="")
    severity = Column(String(20), default="info")  # bullish, bearish, warning, info
    is_read = Column(Boolean, default=False)
    triggered_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="alert_notifications")
    alert = relationship("PriceAlert", back_populates="notifications")


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    symbol = Column(String(32), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    content_json = Column(Text, nullable=False)
    pdf_path = Column(String(500), nullable=True)
    data_source = Column(String(120), default="yfinance + StockSense AI Engine")
    generated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="research_reports")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="reset_tokens")


class RecentlyViewedStock(Base):
    __tablename__ = "recently_viewed_stocks"
    __table_args__ = (
        UniqueConstraint("user_id", "symbol", name="uq_user_recent_symbol"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    viewed_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="recently_viewed")


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    symbol = Column(String(32), nullable=True)
    title = Column(String(200), nullable=False)
    messages_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="chat_conversations")


class PortfolioTransaction(Base):
    __tablename__ = "portfolio_transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(32), index=True, nullable=False)
    tx_type = Column(String(10), nullable=False)  # BUY or SELL
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    notes = Column(String(255), default="")
    executed_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="transactions")


class DailyBriefing(Base):
    __tablename__ = "daily_briefings"
    __table_args__ = (
        UniqueConstraint("user_id", "brief_date", name="uq_user_brief_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    brief_date = Column(Date, index=True, nullable=False)
    greeting = Column(String(160), nullable=False)
    headline = Column(Text, default="")
    portfolio_value = Column(Float, default=0.0)
    portfolio_pnl_pct = Column(Float, default=0.0)
    attention_count = Column(Integer, default=0)
    market_summary_json = Column(Text, default="[]")
    highlights_json = Column(Text, default="[]")
    critical_items_json = Column(Text, default="[]")
    priorities_json = Column(Text, default="[]")
    email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime, nullable=True)
    email_preview_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="daily_briefings")


class DebateRecord(Base):
    __tablename__ = "debate_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    symbol = Column(String(32), index=True, nullable=False)
    company_name = Column(String(200), nullable=False)
    verdict = Column(String(40), nullable=False)
    bull_score = Column(Float, default=50.0)
    bear_score = Column(Float, default=50.0)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="debates")


class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    symbol = Column(String(32), index=True, nullable=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    doc_type = Column(String(64), default="annual_report")  # annual_report, quarterly_report, financial_statement, transcript
    period = Column(String(40), default="FY2026")
    text_content = Column(Text, default="")
    char_count = Column(Integer, default=0)
    chunk_count = Column(Integer, default=0)
    file_path = Column(String(500), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="uploaded_documents")
