"""
clean_categorise.py
-------------------
Cleans data/raw/expenses_raw.csv, categorises uncategorised rows, and writes
analysis-ready tables to data/processed/ (CSV, used by Power BI and the SQL load).

Pipeline steps (each logged into data_quality_stats.json for the DQ report):
  1. Load everything as text (no silent type coercion)
  2. Standardise text (trim, collapse spaces)
  3. Parse dates (multiple formats, timestamps -> calendar date); reject invalid / out-of-window
  4. Parse amounts (strip currency symbols and commas); reject invalid / zero amounts
  5. Resolve txn_type (explicit column, else infer from negative sign); store amount as magnitude
  6. Remove exact duplicate txn_ids (kept = first occurrence)
  7. Normalise category names (synonym map)
  8. Categorise blanks: keyword rules -> else 'Uncategorised'
  9. Build star-schema tables + monthly summary + budget check (Python mirror of the PL/SQL)
"""
import json
import re
from datetime import datetime, date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "expenses_raw.csv"
OUT = ROOT / "data" / "processed"

REPORT_START, REPORT_END = date(2025, 1, 1), date(2025, 12, 31)
DATE_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d-%b-%Y", "%d/%m/%Y"]   # d/m/Y = Indian day-first convention
WARNING_THRESHOLD = 0.90   # keep identical to pkg_budget.c_warning_threshold in PL/SQL

CATEGORIES = [  # (id, name, is_essential)
    (1, "Rent & Housing", "Y"), (2, "Food & Dining", "N"), (3, "Groceries", "Y"), (4, "Utilities", "Y"),
    (5, "Transport", "Y"), (6, "Shopping", "N"), (7, "Entertainment", "N"), (8, "Health", "Y"),
    (9, "Education", "Y"), (10, "Travel", "N"), (11, "Subscriptions", "N"), (12, "Uncategorised", "N"),
]
CATEGORY_ID = {n: i for i, n, _ in CATEGORIES}

MONTHLY_BUDGET = {  # INR per month
    "Rent & Housing": 9000, "Food & Dining": 6500, "Groceries": 2500, "Utilities": 900, "Transport": 2500,
    "Shopping": 3500, "Entertainment": 1800, "Health": 1200, "Education": 1500, "Travel": 2000,
    "Subscriptions": 400, "Uncategorised": 500,
}
OVERALL_MONTHLY_BUDGET = 26000

# raw spelling -> canonical (lower-cased keys)
SYNONYMS = {
    "food": "Food & Dining", "food & dining": "Food & Dining", "food and dining": "Food & Dining",
    "grocery": "Groceries", "groceries": "Groceries",
    "transport": "Transport", "travel - local": "Transport",
    "shopping": "Shopping", "entertainment": "Entertainment", "fun": "Entertainment",
    "subscription": "Subscriptions", "subscriptions": "Subscriptions",
    "rent": "Rent & Housing", "rent & housing": "Rent & Housing",
    "utility": "Utilities", "utilities": "Utilities", "bills": "Utilities",
    "health": "Health", "education": "Education", "travel": "Travel", "uncategorised": "Uncategorised",
}
BLANK_TOKENS = {"", "na", "n/a", "none", "null", "nan", "-"}

# keyword rules, first match wins (order matters)
RULES = [
    ("Food & Dining", ["zomato", "swiggy", "dominos", "pizza", "cafe", "canteen", "restaurant"]),
    ("Groceries", ["bigbasket", "kirana", "grocer", "vegetable", "fruits", "supermarket"]),
    ("Transport", ["uber", "ola ", "ola auto", "metro", "petrol", "fuel", "auto ride", "cab"]),
    ("Subscriptions", ["netflix", "spotify", "prime video", "youtube premium"]),
    ("Shopping", ["amazon", "myntra", "flipkart", "ajio"]),
    ("Health", ["pharmacy", "medicine", "doctor", "clinic", "hospital"]),
    ("Travel", ["irctc", "train ticket", "bus ticket", "flight", "redbus"]),
    ("Education", ["udemy", "course", "stationery", "books", "coursera"]),
    ("Entertainment", ["movie", "pvr", "steam", "bowling", "concert"]),
    ("Utilities", ["electricity", "water", "gas bill", "recharge", "broadband"]),
    ("Rent & Housing", ["rent", "pg ", "hostel"]),
]


def clean_text(x):
    return re.sub(r"\s+", " ", str(x)).strip() if pd.notna(x) else ""


def parse_date(s):
    s = clean_text(s)
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()      # drops the time part -> month-end safe
        except ValueError:
            continue
    return None


def parse_amount(s):
    s = clean_text(s)
    s = re.sub(r"(₹|rs\.?|inr)", "", s, flags=re.I).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def categorise(raw_cat, description):
    """Return (category, source) where source in GIVEN / RULE / DEFAULT."""
    key = clean_text(raw_cat).lower()
    if key not in BLANK_TOKENS:
        if key in SYNONYMS:
            return SYNONYMS[key], "GIVEN"
    desc = clean_text(description).lower() + " "
    for cat, words in RULES:
        if any(w in desc for w in words):
            return cat, "RULE"
    return "Uncategorised", "DEFAULT"


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False, encoding="utf-8")
    stats = {"raw_rows": len(raw)}
    rejected = []

    df = raw.copy()
    for c in df.columns:
        df[c] = df[c].map(clean_text)

    # --- dates & amounts
    df["original_date"] = df["txn_date"]
    df["txn_date"] = df["txn_date"].map(parse_date)
    df["amount_num"] = df["amount"].map(parse_amount)

    def reject(mask, reason):
        nonlocal df
        bad = df[mask].copy()
        bad["reject_reason"] = reason
        rejected.append(bad)
        df = df[~mask].copy()

    reject(df["txn_date"].isna(), "invalid_date")
    reject(df["amount_num"].isna(), "invalid_amount")
    reject(df["txn_date"].map(lambda d: not (REPORT_START <= d <= REPORT_END) if d else True), "outside_reporting_window")
    reject(df["amount_num"] == 0, "zero_amount")

    # --- type resolution
    def resolve_type(row):
        t = row["txn_type"].upper()
        if t in ("EXPENSE", "REFUND"):
            return t
        return "REFUND" if row["amount_num"] < 0 else "EXPENSE"
    df["txn_type"] = df.apply(resolve_type, axis=1)
    df["amount"] = df["amount_num"].abs().round(2)

    # --- duplicates (same txn_id)
    dup = df.duplicated(subset=["txn_id"], keep="first")
    stats["duplicate_rows_removed"] = int(dup.sum())
    rejected.append(df[dup].assign(reject_reason="duplicate_txn_id"))
    df = df[~dup].copy()

    # --- categorisation
    res = df.apply(lambda r: categorise(r["category"], r["description"]), axis=1)
    df["category_name"] = res.map(lambda x: x[0])
    df["category_source"] = res.map(lambda x: x[1])
    df["category_id"] = df["category_name"].map(CATEGORY_ID)
    stats["category_source_counts"] = df["category_source"].value_counts().to_dict()
    stats["category_given_but_variant"] = int(
        ((df["category_source"] == "GIVEN") & (df["category"] != df["category_name"])).sum())

    # --- fact table
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["date_key"] = df["txn_date"].dt.strftime("%Y%m%d").astype(int)
    df["signed_amount"] = df.apply(lambda r: -r["amount"] if r["txn_type"] == "REFUND" else r["amount"], axis=1).round(2)
    df["month_start"] = df["txn_date"].dt.to_period("M").dt.to_timestamp()
    fact = df.sort_values(["txn_date", "txn_id"])[
        ["txn_id", "date_key", "txn_date", "category_id", "category_name", "description", "amount",
         "txn_type", "signed_amount", "payment_mode", "category_source"]].reset_index(drop=True)
    fact.insert(0, "expense_id", range(1, len(fact) + 1))
    fact["txn_date"] = fact["txn_date"].dt.strftime("%Y-%m-%d")

    # --- dimensions
    dim_category = pd.DataFrame(CATEGORIES, columns=["category_id", "category_name", "is_essential"])
    days = pd.date_range(REPORT_START, REPORT_END, freq="D")
    dim_date = pd.DataFrame({"full_date": days})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
    dim_date["month_start"] = dim_date["full_date"].dt.to_period("M").dt.to_timestamp()
    dim_date["month_end"] = dim_date["full_date"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()
    dim_date["day_of_month"] = dim_date["full_date"].dt.day
    dim_date["day_name"] = dim_date["full_date"].dt.strftime("%a")
    dim_date["is_month_end"] = (dim_date["full_date"] == dim_date["month_end"]).map({True: "Y", False: "N"})
    dim_date["is_weekend"] = dim_date["full_date"].dt.dayofweek.ge(5).map({True: "Y", False: "N"})
    dim_month = dim_date[["month_start", "year_num", "month_num", "month_name"]].drop_duplicates().reset_index(drop=True)
    dim_month["month_label"] = dim_month["month_start"].dt.strftime("%Y-%m")
    for c in ("full_date", "month_start", "month_end"):
        dim_date[c] = dim_date[c].dt.strftime("%Y-%m-%d")
    dim_month["month_start"] = dim_month["month_start"].dt.strftime("%Y-%m-%d")

    months = dim_month["month_start"].tolist()
    budget = pd.DataFrame([(i + 1, CATEGORY_ID[c], m, float(a)) for i, (c, m, a) in enumerate(
        (c, m, a) for m in months for c, a in MONTHLY_BUDGET.items())],
        columns=["budget_id", "category_id", "month_start", "budget_amount"])
    budget_overall = pd.DataFrame({"month_start": months, "budget_amount": float(OVERALL_MONTHLY_BUDGET)})

    # --- monthly summary (reconciliation basis)
    f = fact.copy()
    f["month"] = f["txn_date"].str[:7]
    monthly = f.groupby("month").apply(lambda g: pd.Series({
        "gross_spend": round(g.loc[g.txn_type == "EXPENSE", "amount"].sum(), 2),
        "refunds": round(g.loc[g.txn_type == "REFUND", "amount"].sum(), 2),
        "net_spend": round(g["signed_amount"].sum(), 2),
        "txn_count": len(g)}), include_groups=False).reset_index()
    cat_month = f.groupby(["month", "category_name"], as_index=False)["signed_amount"].sum().round(2) \
        .rename(columns={"signed_amount": "net_spend"})

    # --- budget check (Python mirror of pkg_budget; used to cross-validate PL/SQL output)
    alerts = []
    for m in sorted(cat_month["month"].unique()):
        for c, bud in MONTHLY_BUDGET.items():
            act = cat_month.loc[(cat_month.month == m) & (cat_month.category_name == c), "net_spend"].sum()
            status = status_for(act, bud)
            if status != "OK":
                alerts.append((m + "-01", "CATEGORY", c, bud, round(act, 2), round(act - bud, 2),
                               round(act / bud * 100, 2), status))
        act = monthly.loc[monthly.month == m, "net_spend"].sum()
        status = status_for(act, OVERALL_MONTHLY_BUDGET)
        if status != "OK":
            alerts.append((m + "-01", "OVERALL", "ALL", OVERALL_MONTHLY_BUDGET, round(act, 2),
                           round(act - OVERALL_MONTHLY_BUDGET, 2), round(act / OVERALL_MONTHLY_BUDGET * 100, 2), status))
    expected_alerts = pd.DataFrame(alerts, columns=["month_start", "scope", "category_name", "budget_amount",
                                                    "actual_spend", "overspend_amount", "pct_used", "status"])

    # --- write
    fact.to_csv(OUT / "fact_expense.csv", index=False)
    dim_category.to_csv(OUT / "dim_category.csv", index=False)
    dim_date.to_csv(OUT / "dim_date.csv", index=False)
    dim_month.to_csv(OUT / "dim_month.csv", index=False)
    budget.to_csv(OUT / "budget.csv", index=False)
    budget_overall.to_csv(OUT / "budget_overall.csv", index=False)
    monthly.to_csv(OUT / "monthly_summary.csv", index=False)
    cat_month.to_csv(OUT / "category_month_summary.csv", index=False)
    expected_alerts.to_csv(OUT / "expected_budget_alerts.csv", index=False)
    rej = pd.concat(rejected, ignore_index=True)
    rej_out = rej[["txn_id", "txn_date", "description", "category", "amount", "reject_reason"]].copy() if len(rej) else rej
    rej_out["txn_date"] = rej["original_date"]
    rej_out.to_csv(OUT / "rejected_rows.csv", index=False)

    stats.update({
        "rejected_by_reason": rej["reject_reason"].value_counts().to_dict(),
        "clean_rows": len(fact),
        "refund_rows": int((fact.txn_type == "REFUND").sum()),
        "uncategorised_rows": int((fact.category_name == "Uncategorised").sum()),
        "rule_categorised_rows": int((fact.category_source == "RULE").sum()),
        "month_end_rows": int(fact["date_key"].isin(dim_date.loc[dim_date.is_month_end == "Y", "date_key"]).sum()),
        "timestamp_rows_in_raw": int(raw["txn_date"].str.contains(":").sum()),
        "currency_symbol_amounts": int(raw["amount"].str.contains("₹|Rs", regex=True).sum()),
        "blank_category_rows_in_raw": int(raw["category"].map(lambda x: clean_text(x).lower() in BLANK_TOKENS).sum()),
        "total_net_spend": round(float(fact["signed_amount"].sum()), 2),
        "alerts_expected": len(expected_alerts),
    })
    (OUT / "data_quality_stats.json").write_text(json.dumps(stats, indent=2, default=str))
    return stats


def status_for(actual, budget):
    """Must mirror pkg_budget.budget_status in sql/03_plsql_budget_check.sql."""
    if budget is None or budget <= 0:
        return "OK"
    if actual > budget:
        return "BREACH"
    if actual >= WARNING_THRESHOLD * budget:
        return "WARNING"
    return "OK"


if __name__ == "__main__":
    s = run()
    print(json.dumps(s, indent=2, default=str))
