"""Natural Language Stock Screener: converts plain English queries into structured filters."""
import re
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models import Company
from app.services.market_data import serialize_company

SECTOR_ALIASES = {
    "bank": "Banking & Finance", "banking": "Banking & Finance", "finance": "Banking & Finance", "nbfc": "Banking & Finance",
    "it": "Information Technology", "tech": "Information Technology", "software": "Information Technology",
    "auto": "Automobiles", "automobile": "Automobiles", "ev": "Automobiles", "car": "Automobiles",
    "pharma": "Pharma", "healthcare": "Pharma", "medicine": "Pharma",
    "fmcg": "FMCG", "consumer": "FMCG",
    "energy": "Energy", "oil": "Energy", "gas": "Energy",
    "power": "Power & Utilities", "utility": "Power & Utilities", "utilities": "Power & Utilities",
    "telecom": "Telecom", "infra": "Infrastructure", "infrastructure": "Infrastructure",
}


def parse_nl_query(query: str) -> List[Dict[str, Any]]:
    q = (query or "").lower()
    filters: List[Dict[str, Any]] = []

    patterns = [
        ("revenue_growth", r"revenue\s*growth\s*(?:above|over|greater than|>|>=)\s*(-?\d+(?:\.\d+)?)", ">=", "Revenue Growth (%)"),
        ("revenue_growth", r"revenue\s*growth\s*(?:below|under|less than|<|<=)\s*(-?\d+(?:\.\d+)?)", "<=", "Revenue Growth (%)"),
        ("roe", r"roe\s*(?:above|over|greater than|>|>=)\s*(\d+(?:\.\d+)?)", ">=", "ROE (%)"),
        ("roe", r"roe\s*(?:below|under|less than|<|<=)\s*(\d+(?:\.\d+)?)", "<=", "ROE (%)"),
        ("roce", r"roce\s*(?:above|over|greater than|>|>=)\s*(\d+(?:\.\d+)?)", ">=", "ROCE (%)"),
        ("pe_ratio", r"p/?e\s*(?:below|under|less than|<|<=)\s*(\d+(?:\.\d+)?)", "<=", "P/E Ratio"),
        ("pe_ratio", r"p/?e\s*(?:above|over|greater than|>|>=)\s*(\d+(?:\.\d+)?)", ">=", "P/E Ratio"),
        ("pb_ratio", r"p/?b\s*(?:below|under|less than|<|<=)\s*(\d+(?:\.\d+)?)", "<=", "P/B Ratio"),
        ("debt_to_equity", r"(?:debt(?:[- ]to[- ]equity)?|d/?e)\s*(?:below|under|less than|<|<=)\s*(\d+(?:\.\d+)?)", "<=", "Debt-to-Equity"),
        ("net_profit_margin", r"(?:net\s*)?profit\s*margin\s*(?:above|over|greater than|>|>=)\s*(\d+(?:\.\d+)?)", ">=", "Net Profit Margin (%)"),
        ("dividend_yield", r"dividend(?:\s*yield)?\s*(?:above|over|greater than|>|>=)\s*(\d+(?:\.\d+)?)", ">=", "Dividend Yield (%)"),
        ("beta", r"beta\s*(?:below|under|less than|<|<=)\s*(\d+(?:\.\d+)?)", "<=", "Beta"),
    ]
    for field, pat, op, label in patterns:
        m = re.search(pat, q)
        if m:
            filters.append({"field": field, "op": op, "value": float(m.group(1)), "label": label})

    # Qualitative shortcuts
    if "low debt" in q or "debt free" in q or "debt-free" in q:
        if not any(f["field"] == "debt_to_equity" for f in filters):
            filters.append({"field": "debt_to_equity", "op": "<=", "value": 0.5, "label": "Debt-to-Equity (Low Debt)"})
    if "high dividend" in q:
        if not any(f["field"] == "dividend_yield" for f in filters):
            filters.append({"field": "dividend_yield", "op": ">=", "value": 1.5, "label": "Dividend Yield (High)"})
    if "undervalued" in q or "cheap valuation" in q:
        if not any(f["field"] == "pe_ratio" for f in filters):
            filters.append({"field": "pe_ratio", "op": "<=", "value": 25.0, "label": "P/E Ratio (Value)"})
    if "high growth" in q:
        if not any(f["field"] == "revenue_growth" for f in filters):
            filters.append({"field": "revenue_growth", "op": ">=", "value": 12.0, "label": "Revenue Growth (High)"})
    if "high roe" in q or "profitable" in q:
        if not any(f["field"] == "roe" for f in filters):
            filters.append({"field": "roe", "op": ">=", "value": 15.0, "label": "ROE (Quality)"})

    for kw, sector_name in SECTOR_ALIASES.items():
        if re.search(r"\b" + re.escape(kw) + r"\b", q):
            filters.append({"field": "sector", "op": "==", "value": sector_name, "label": "Sector"})
            break

    return filters


SORT_METRICS = [
    ("forward_pe", "Forward P/E", r"\bforward\s*p/?e\b"),
    ("pe_ratio", "P/E Ratio", r"\b(p/?e(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+earnings|valuation)\b"),
    ("pb_ratio", "P/B Ratio", r"\b(p/?b(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+book)\b"),
    ("ps_ratio", "P/S Ratio", r"\b(p/?s(?:\s*rat(?:io|ion))?|price[\s-]+to[\s-]+sales)\b"),
    ("roe", "ROE (%)", r"\b(roe|return\s*on\s*equity)\b"),
    ("roce", "ROCE (%)", r"\b(roce|return\s*on\s*capital)\b"),
    ("eps", "EPS", r"\b(eps|earnings\s*per\s*share)\b"),
    ("revenue_growth", "Revenue Growth (%)", r"\b(revenue\s*growth|sales\s*growth|fastest\s*growing)\b"),
    ("earnings_growth", "Earnings Growth (%)", r"\b(earnings\s*growth|profit\s*growth)\b"),
    ("net_profit_margin", "Net Profit Margin (%)", r"\b(net\s*(?:profit\s*)?margin|profit\s*margin|margins?)\b"),
    ("debt_to_equity", "Debt-to-Equity", r"\b(debt(?:[\s-]+to[\s-]+equity)?|d/?e|leverage)\b"),
    ("dividend_yield", "Dividend Yield (%)", r"\b(dividend(?:\s*yield)?|dividends?)\b"),
    ("market_cap", "Market Cap", r"\b(market\s*cap|largest|biggest|smallest)\b"),
    ("day_change_pct", "Day Change (%)", r"\b(gainer|loser|day\s*change|today)\b"),
    ("volume", "Volume", r"\b(volume|most\s*traded|most\s*active)\b"),
    ("beta", "Beta", r"\bbeta\b"),
    ("last_price", "Share Price", r"\b(share\s*price|stock\s*price|price|costliest)\b"),
]


def parse_sort_intent(query: str):
    q = (query or "").lower()
    has_order = bool(re.search(r"\b(highest|lowest|top|bottom|best|worst|most|least|largest|biggest|smallest|cheapest|costliest|expensive|max|min|rank|sort)\b", q))
    if not has_order:
        return None
    asc = bool(re.search(r"\b(lowest|least|smallest|cheapest|minimum|min|worst|bottom|loser|safest)\b", q))
    for field, label, pat in SORT_METRICS:
        if re.search(pat, q):
            return {"field": field, "label": label, "descending": not asc}
    return None


def run_nl_screener(db: Session, query: str) -> Dict[str, Any]:
    filters = parse_nl_query(query)
    sort_spec = parse_sort_intent(query)
    companies = db.query(Company).filter(~Company.symbol.startswith("^")).all()

    matched = []
    for c in companies:
        ok = True
        for f in filters:
            val = getattr(c, f["field"], None)
            if f["op"] == "==":
                if (val or "").lower() != str(f["value"]).lower():
                    ok = False
                    break
            else:
                if val is None:
                    ok = False
                    break
                if f["op"] == ">=" and float(val) < float(f["value"]):
                    ok = False
                    break
                if f["op"] == "<=" and float(val) > float(f["value"]):
                    ok = False
                    break
        if ok:
            matched.append(serialize_company(c))

    if sort_spec:
        field = sort_spec["field"]
        desc = sort_spec["descending"]
        # Put companies with valid metric values first (skip negative/zero P/E when sorting lowest)
        valid = [m for m in matched if m.get(field) is not None and not (field in ("pe_ratio", "forward_pe", "pb_ratio") and not desc and m[field] <= 0)]
        valid.sort(key=lambda x: float(x[field]), reverse=desc)
        matched = valid
        order_word = "Highest" if desc else "Lowest"
        filters_display = filters + [{"field": field, "op": "SORT", "value": order_word, "label": f"Sort {sort_spec['label']}"}]
        explanation = f"Sorted {len(matched)} matching NSE companies by {order_word} {sort_spec['label']}" + (f" with {len(filters)} filter(s)." if filters else ".")
        return {
            "query": query,
            "parsed_filters": filters_display,
            "match_count": len(matched),
            "results": matched,
            "explanation": explanation,
        }

    matched.sort(key=lambda x: (x.get("roe") or 0) + (x.get("revenue_growth") or 0), reverse=True)
    explanation = (
        f"Parsed {len(filters)} structured filter(s) from your query and found {len(matched)} matching NSE companies."
        if filters
        else f"No strict numeric thresholds detected — displaying top {len(matched)} NSE companies ranked by combined ROE & Revenue Growth."
    )
    return {
        "query": query,
        "parsed_filters": filters,
        "match_count": len(matched),
        "results": matched,
        "explanation": explanation,
    }
