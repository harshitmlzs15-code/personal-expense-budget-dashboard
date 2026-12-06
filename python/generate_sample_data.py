"""
generate_sample_data.py
-----------------------
Creates a self-generated, deliberately messy personal-expense CSV for FY 2025
(Jan-Dec) plus an INDEPENDENT ground-truth file used to verify the pipeline.

Outputs (data/raw/):
  expenses_raw.csv            messy source file the pipeline must clean
  ground_truth_monthly.csv    expected net spend per month (computed BEFORE noise)
  ground_truth_category.csv   expected net spend per month + category
  ground_truth_txn.csv        expected clean category/amount per txn_id

Edge cases deliberately injected (project "Key Test Cases"):
  * uncategorised expenses (blank category; some rule-resolvable, some not)
  * refund entries (negative amounts / type = Refund)
  * month-end boundary dates (28/29/30/31st and 1st, some with 23:59 timestamps)
Plus data-quality noise: duplicates, mixed date formats, currency symbols,
category spelling variants, impossible dates, bad amounts, out-of-window dates.
"""
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
YEAR = 2025
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# description pools: (description, canonical category, low, high)
POOL = {
    "Food & Dining": [("Zomato order", 180, 520), ("Swiggy order", 160, 480), ("Canteen lunch", 60, 140),
                      ("Cafe coffee", 90, 260), ("Dominos pizza", 250, 600)],
    "Groceries": [("BigBasket groceries", 300, 900), ("Local kirana store", 80, 350), ("Fruits and vegetables", 100, 300)],
    "Transport": [("Uber ride", 90, 380), ("Ola auto", 40, 160), ("Metro recharge", 100, 400), ("Petrol", 200, 500)],
    "Entertainment": [("Movie ticket PVR", 250, 700), ("Steam game purchase", 200, 900), ("Bowling night", 200, 500)],
    "Shopping": [("Amazon purchase", 300, 2400), ("Myntra clothes", 500, 2200), ("Flipkart order", 250, 2000)],
    "Health": [("Pharmacy medicines", 80, 450), ("Doctor consultation", 300, 700)],
    "Education": [("Udemy course", 400, 900), ("Stationery and books", 100, 700), ("Coding platform subscription", 300, 800)],
    "Travel": [("IRCTC train ticket", 300, 1200), ("Bus ticket home", 250, 700)],
    "Utilities": [("Electricity bill", 250, 600), ("Water and gas bill", 100, 300)],
}
FIXED = [  # (day, description, category, amount)
    (1, "Hostel PG rent", "Rent & Housing", 7500.00),
    (5, "Mobile recharge Jio", "Utilities", 299.00),
    (12, "Netflix subscription", "Subscriptions", 199.00),
    (18, "Spotify premium", "Subscriptions", 119.00),
]
# descriptions the rule engine can resolve when category is blank (must stay in sync with clean_categorise.py rules)
RESOLVABLE = ["Zomato order", "Swiggy order", "BigBasket groceries", "Uber ride", "Ola auto",
              "Amazon purchase", "Myntra clothes", "Netflix subscription", "Pharmacy medicines", "IRCTC train ticket"]
UNRESOLVABLE = ["Misc payment", "UPI transfer to friend", "Cash withdrawal", "Payment ref 88231", "Unknown merchant"]
CAT_BY_DESC = {d: c for c, items in POOL.items() for d, _, _ in items}
CAT_BY_DESC.update({d: c for _, d, c, _ in FIXED})
RANGE_BY_DESC = {d: (lo, hi) for items in POOL.values() for d, lo, hi in items}
RANGE_BY_DESC["Netflix subscription"] = (199.0, 199.0)

MESSY_NAMES = {
    "Food & Dining": ["food", "FOOD & DINING", " Food & Dining ", "Food and Dining"],
    "Groceries": ["grocery", "GROCERIES", "groceries "],
    "Transport": ["transport", "TRANSPORT", "Travel - local"],
    "Shopping": ["shopping", "SHOPPING "],
    "Entertainment": ["entertainment", "Fun"],
    "Subscriptions": ["subscription", "SUBSCRIPTIONS"],
    "Rent & Housing": ["rent", "Rent"],
    "Utilities": ["utility", "Bills", "UTILITIES"],
}


def month_range(m):
    start = date(YEAR, m, 1)
    nxt = date(YEAR + (m == 12), (m % 12) + 1, 1)
    return start, nxt - timedelta(days=1)


def build_transactions(rng):
    """Return list of dicts with clean truth values."""
    txns, n = [], 0

    def add(d, desc, cat, amt, ttype="EXPENSE", ts=None, blank_cat=False, mode=None):
        nonlocal n
        n += 1
        txns.append(dict(txn_id=f"TXN{n:05d}", date=d, ts=ts, desc=desc, cat=cat, amt=round(amt, 2),
                         ttype=ttype, blank_cat=blank_cat, mode=mode or rng.choice(["UPI", "UPI", "Card", "Cash", "NetBanking"])))

    for m in range(1, 13):
        first, last = month_range(m)
        for day, desc, cat, amt in FIXED:
            add(date(YEAR, m, day), desc, cat, amt, mode="UPI")
        # random spending
        plan = {"Food & Dining": rng.randint(16, 22), "Groceries": rng.randint(3, 5), "Transport": rng.randint(7, 11),
                "Entertainment": rng.randint(1, 3), "Shopping": rng.randint(1, 3), "Health": rng.randint(0, 2),
                "Education": rng.randint(0, 2), "Travel": rng.randint(0, 2), "Utilities": rng.randint(0, 1)}
        # seasonal spikes to make budget breaches realistic
        if m == 10: plan["Shopping"] += 3          # festive season
        if m == 12: plan["Travel"] += 3; plan["Shopping"] += 2   # winter trip
        if m == 8: plan["Education"] += 2          # semester books/courses
        for cat, k in plan.items():
            for _ in range(k):
                desc, lo, hi = rng.choice(POOL[cat])
                d = first + timedelta(days=rng.randint(0, (last - first).days))
                add(d, desc, cat, rng.uniform(lo, hi))
        # month-end boundary rows (last day, with a 23:59 timestamp) and first-day rows
        add(last, "Late night Swiggy order", "Food & Dining", rng.uniform(200, 450),
            ts=datetime(last.year, last.month, last.day, 23, 59, 0))
        add(last, "Month-end Uber ride", "Transport", rng.uniform(100, 300))
        nm_first = last + timedelta(days=1)
        if nm_first.year == YEAR:
            add(nm_first, "Midnight Zomato order", "Food & Dining", rng.uniform(200, 400),
                ts=datetime(nm_first.year, nm_first.month, nm_first.day, 0, 1, 0))
        # blank-category rows: resolvable by rules and unresolvable
        for _ in range(2):
            desc = rng.choice(RESOLVABLE)
            cat = CAT_BY_DESC[desc]
            lo, hi = RANGE_BY_DESC[desc]
            d = first + timedelta(days=rng.randint(0, (last - first).days))
            add(d, desc, cat, rng.uniform(lo, hi), blank_cat=True)
        if m % 2 == 1:
            d = first + timedelta(days=rng.randint(0, (last - first).days))
            add(d, rng.choice(UNRESOLVABLE), "Uncategorised", rng.uniform(100, 700), blank_cat=True)
    # refunds (reference a category; amount stored as magnitude)
    for m, desc, cat, amt in [(2, "Amazon refund - returned item", "Shopping", 899.00),
                              (4, "Zomato refund - wrong order", "Food & Dining", 310.00),
                              (6, "Myntra refund - size exchange", "Shopping", 1299.00),
                              (7, "IRCTC cancellation refund", "Travel", 640.00),
                              (9, "Swiggy refund - late delivery", "Food & Dining", 220.00),
                              (11, "Flipkart refund - defective", "Shopping", 1450.00)]:
        first, last = month_range(m)
        d = last if m in (6, 9) else first + timedelta(days=rng.randint(5, 25))   # two refunds on month-end
        add(d, desc, cat, amt, ttype="REFUND")
    return txns


def fmt_date(t, rng, kind):
    d = t["ts"] if t["ts"] else t["date"]
    if t["ts"]:
        return d.strftime("%Y-%m-%d %H:%M:%S")
    return {0: d.strftime("%Y-%m-%d"), 1: d.strftime("%d-%b-%Y"), 2: d.strftime("%d/%m/%Y")}[kind]


def main():
    rng = random.Random(SEED)
    txns = build_transactions(rng)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # ---------- ground truth (before any noise) ----------
    monthly, catmonth = {}, {}
    for t in txns:
        sign = -1 if t["ttype"] == "REFUND" else 1
        key = f"{t['date'].year}-{t['date'].month:02d}"
        monthly[key] = round(monthly.get(key, 0) + sign * t["amt"], 2)
        ck = (key, t["cat"])
        catmonth[ck] = round(catmonth.get(ck, 0) + sign * t["amt"], 2)

    with open(RAW_DIR / "ground_truth_monthly.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["month", "expected_net_spend"])
        for k in sorted(monthly): w.writerow([k, f"{monthly[k]:.2f}"])
    with open(RAW_DIR / "ground_truth_category.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["month", "category", "expected_net_spend"])
        for (k, c) in sorted(catmonth): w.writerow([k, c, f"{catmonth[(k, c)]:.2f}"])
    with open(RAW_DIR / "ground_truth_txn.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["txn_id", "txn_date", "expected_category", "expected_type", "expected_amount"])
        for t in txns:
            w.writerow([t["txn_id"], t["date"].isoformat(), t["cat"], t["ttype"], f"{t['amt']:.2f}"])

    # ---------- build messy raw file ----------
    rows = []
    for t in txns:
        cat = t["cat"]
        if t["blank_cat"]:
            cat_raw = rng.choice(["", "", "   ", "NA"])
        elif cat in MESSY_NAMES and rng.random() < 0.18:
            cat_raw = rng.choice(MESSY_NAMES[cat])
        else:
            cat_raw = cat
        amt = t["amt"]
        # refunds appear either as negative amounts or positive with type=Refund
        if t["ttype"] == "REFUND":
            amt_val = -amt if rng.random() < 0.6 else amt
        else:
            amt_val = amt
        r = rng.random()
        if r < 0.06:
            amt_raw = f"₹{amt_val:,.2f}"
        elif r < 0.09:
            amt_raw = f"Rs. {amt_val:,.2f}"
        else:
            amt_raw = f"{amt_val:.2f}"
        ttype_raw = {"EXPENSE": rng.choice(["Expense", "expense", "EXPENSE"]),
                     "REFUND": rng.choice(["Refund", "refund", "REFUND"])}[t["ttype"]]
        if t["ttype"] == "REFUND" and amt_val < 0 and rng.random() < 0.4:
            ttype_raw = ""     # type missing -> infer from negative sign
        rows.append([t["txn_id"], fmt_date(t, rng, rng.randint(0, 2)), t["desc"], cat_raw, amt_raw, ttype_raw, t["mode"]])

    # data-quality noise (NOT part of ground truth)
    rows += [rows[10][:], rows[55][:], rows[120][:], rows[200][:], rows[333][:]]          # exact duplicates
    rows += [
        ["TXN90001", "31/02/2025", "Impossible date entry", "Shopping", "500.00", "Expense", "UPI"],   # invalid date
        ["TXN90002", "2025-03-14", "Amount missing entry", "Food & Dining", "N/A", "Expense", "UPI"],  # bad amount
        ["TXN90003", "2024-12-31", "Last year's bill", "Utilities", "420.00", "Expense", "UPI"],       # out of window
        ["TXN90004", "2025-05-09", "Zero amount entry", "Transport", "0.00", "Expense", "Cash"],       # zero amount
        ["TXN90005", "not a date", "Garbled row", "Health", "250.00", "Expense", "UPI"],               # invalid date
    ]
    rng.shuffle(rows)
    with open(RAW_DIR / "expenses_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["txn_id", "txn_date", "description", "category", "amount", "txn_type", "payment_mode"])
        w.writerows(rows)
    print(f"Generated {len(rows)} raw rows from {len(txns)} true transactions -> {RAW_DIR}")


if __name__ == "__main__":
    main()
