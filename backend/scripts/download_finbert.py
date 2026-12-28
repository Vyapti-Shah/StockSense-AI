"""Optional script to download ProsusAI/finbert strictly inside d:\Stock_researcher\.cache\huggingface."""
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
os.environ["HF_HOME"] = str(ROOT_DIR / ".cache" / "huggingface")

print(f"Downloading ProsusAI/finbert into {os.environ['HF_HOME']} ...")
print("Requires: pip install torch transformers (inside backend/.venv)")
try:
    from transformers import pipeline
    p = pipeline("sentiment-analysis", model="ProsusAI/finbert")
    print("Test prediction:", p("Company reports 25% jump in quarterly net profit."))
    print("Done! Set USE_HF_FINBERT=true in .env to enable.")
except Exception as e:
    print(f"Failed: {e}")
