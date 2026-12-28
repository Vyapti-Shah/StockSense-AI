"""Idempotent migration adding compound rule columns to price_alerts & creating alert_notifications."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import engine, Base
import app.models  # noqa

with engine.begin() as conn:
    cols = [r[1] for r in conn.exec_driver_sql("PRAGMA table_info(price_alerts)").fetchall()]
    additions = [
        ("logic_op", "VARCHAR(8) DEFAULT 'AND'"),
        ("conditions_json", "TEXT DEFAULT '[]'"),
        ("last_result_json", "TEXT DEFAULT '[]'"),
        ("last_evaluated_at", "DATETIME"),
    ]
    for col, ddl in additions:
        if col not in cols:
            conn.exec_driver_sql(f"ALTER TABLE price_alerts ADD COLUMN {col} {ddl}")
            print(f"  + Added price_alerts.{col}")

Base.metadata.create_all(bind=engine)
print("✅ Smart Alerts DB schema synced!")
