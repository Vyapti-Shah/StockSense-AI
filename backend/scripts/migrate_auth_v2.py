"""Safe idempotent SQLite/SQLAlchemy migration adding Auth v2 profile fields,
user_id ownership on research_reports, and new per-user tables without losing seeded NSE data.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.database import engine, Base, SessionLocal
from app.models import User, ResearchReport
from app.auth import hash_password


def _add_column_if_missing(conn, table: str, column: str, ddl: str):
    cols = [r[1] for r in conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
        print(f"  + Added {table}.{column}")


def migrate():
    print("Running StockSense AI Auth v2 migration...")
    with engine.begin() as conn:
        user_cols = [
            ("first_name", "VARCHAR(80) DEFAULT ''"),
            ("last_name", "VARCHAR(80) DEFAULT ''"),
            ("company", "VARCHAR(150) DEFAULT ''"),
            ("phone", "VARCHAR(40) DEFAULT ''"),
            ("address", "VARCHAR(255) DEFAULT ''"),
            ("country", "VARCHAR(80) DEFAULT 'India'"),
            ("city", "VARCHAR(80) DEFAULT ''"),
            ("state", "VARCHAR(80) DEFAULT ''"),
            ("zip_code", "VARCHAR(24) DEFAULT ''"),
            ("avatar_url", "TEXT DEFAULT ''"),
            ("email_verified", "BOOLEAN DEFAULT 1"),
            ("terms_accepted", "BOOLEAN DEFAULT 1"),
            ("preferences_json", "TEXT DEFAULT '{\"default_exchange\":\"NSE\",\"risk_profile\":\"Moderate\",\"email_alerts\":true,\"chart_mode\":\"candlestick\"}'"),
            ("updated_at", "DATETIME"),
        ]
        for col, ddl in user_cols:
            _add_column_if_missing(conn, "users", col, ddl)
        _add_column_if_missing(conn, "research_reports", "user_id", "INTEGER REFERENCES users(id)")

    # Create all new tables (password_reset_tokens, recently_viewed_stocks, chat_conversations, portfolio_transactions)
    Base.metadata.create_all(bind=engine)

    # Split demo user's name & upgrade password hash to Argon2id
    db = SessionLocal()
    try:
        demo = db.query(User).filter(User.email == "demo@stocksense.ai").first()
        if demo:
            if not demo.first_name:
                parts = demo.full_name.split(" ", 1)
                demo.first_name = parts[0]
                demo.last_name = parts[1] if len(parts) > 1 else ""
            if not demo.company:
                demo.company = "StockSense Demo Investor"
            if not demo.city:
                demo.city = "Mumbai"
                demo.state = "Maharashtra"
                demo.country = "India"
            if not demo.password_hash.startswith("$argon2"):
                demo.password_hash = hash_password("StockSense@2026")
            # Attach any legacy unowned reports to demo user
            db.query(ResearchReport).filter(ResearchReport.user_id.is_(None)).update({"user_id": demo.id})
            db.commit()
            print(f"  ✓ Upgraded demo account ({demo.email}, id={demo.id}) to Argon2id & populated profile.")
    finally:
        db.close()

    print("✅ Auth v2 migration complete!")


if __name__ == "__main__":
    migrate()
