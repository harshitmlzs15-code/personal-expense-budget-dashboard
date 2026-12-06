"""
test_pipeline.py - automated test cases for Project 9 (run:  python -m pytest -v python/)

Maps to the project sheet:
  Key Test Cases     : uncategorised expense, refund entries, month-end boundary dates
  Acceptance criteria: monthly totals match source; budget breach flagged; category + trend data present
"""
import re
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import clean_categorise as cc
import generate_sample_data as gen
import generate_sql_scripts as gs
import reconcile

ROOT = Path(__file__).resolve().parents[1]
P, RAW, SQL = ROOT / "data" / "processed", ROOT / "data" / "raw", ROOT / "sql"


@pytest.fixture(scope="session", autouse=True)
def build_everything():
    gen.main()
    cc.run()
    gs.build_load()
    gs.build_tests()


@pytest.fixture(scope="session")
def fact(build_everything):
    return pd.read_csv(P / "fact_expense.csv", keep_default_na=False)


@pytest.fixture(scope="session")
def truth(build_everything):
    return pd.read_csv(RAW / "ground_truth_txn.csv")


# ---------------------------------------------------------------- acceptance: monthly totals
def test_monthly_totals_match_source_exactly():
    df = reconcile.reconcile()
    assert len(df) == 12
    assert (df["status"] == "MATCH").all(), df[df.status != "MATCH"]


def test_category_month_totals_match_source():
    gt = pd.read_csv(RAW / "ground_truth_category.csv")
    got = pd.read_csv(P / "category_month_summary.csv").rename(columns={"category_name": "category", "net_spend": "got"})
    m = gt.merge(got, on=["month", "category"], how="outer").fillna(0)
    assert ((m["expected_net_spend"] - m["got"]).abs() < 0.005).all()


def test_every_transaction_matches_ground_truth(fact, truth):
    assert set(fact.txn_id) == set(truth.txn_id), "missing or extra transactions after cleaning"
    m = fact.merge(truth, on="txn_id")
    assert (m.txn_date_x == m.txn_date_y).all()
    assert (m.category_name == m.expected_category).all()
    assert (m.txn_type == m.expected_type).all()
    assert ((m.amount - m.expected_amount).abs() < 0.005).all()


# ---------------------------------------------------------------- key test case: refunds
def test_refunds_reduce_spend(fact):
    ref = fact[fact.txn_type == "REFUND"]
    assert len(ref) == 6
    assert (ref.signed_amount < 0).all() and (ref.amount > 0).all()
    ms = pd.read_csv(P / "monthly_summary.csv")
    assert ((ms.gross_spend - ms.refunds - ms.net_spend).abs() < 0.005).all()
    assert ms.refunds.sum() == pytest.approx(ref.amount.sum())


def test_refund_type_inferred_from_negative_sign_when_type_blank():
    raw = pd.read_csv(gen.RAW_DIR / "expenses_raw.csv", dtype=str, keep_default_na=False)
    blank_type_neg = raw[(raw.txn_type == "") & (raw.amount.map(cc.parse_amount) < 0)]
    assert len(blank_type_neg) >= 1, "generator should include refunds with blank type"
    fact = pd.read_csv(P / "fact_expense.csv")
    assert (fact.set_index("txn_id").loc[blank_type_neg.txn_id, "txn_type"] == "REFUND").all()


# ---------------------------------------------------------------- key test case: uncategorised
def test_uncategorised_never_dropped_or_null(fact):
    assert (fact.category_name != "").all() and fact.category_id.notna().all()
    unc = fact[fact.category_name == "Uncategorised"]
    assert len(unc) == 6 and (unc.category_source == "DEFAULT").all()


def test_blank_category_resolved_by_rules_when_possible(fact, truth):
    raw = pd.read_csv(gen.RAW_DIR / "expenses_raw.csv", dtype=str, keep_default_na=False)
    blank = raw[raw.category.map(lambda x: cc.clean_text(x).lower() in cc.BLANK_TOKENS)].drop_duplicates("txn_id")
    f = fact.set_index("txn_id").loc[blank.txn_id.drop_duplicates()]
    assert set(f.category_source) <= {"RULE", "DEFAULT"}
    assert (f.category_source == "RULE").sum() == 24 and (f.category_source == "DEFAULT").sum() == 6


def test_category_spelling_variants_normalised(fact):
    allowed = {n for _, n, _ in cc.CATEGORIES}
    assert set(fact.category_name) <= allowed


# ---------------------------------------------------------------- key test case: month-end boundaries
def test_month_end_rows_stay_in_their_month(fact):
    f = fact.copy()
    f["d"] = pd.to_datetime(f.txn_date)
    last_day_rows = f[f.d.dt.is_month_end]
    assert len(last_day_rows) >= 24
    assert set(last_day_rows.d.dt.month) == set(range(1, 13))
    # 23:59 timestamped rows keep the same calendar day; 00:01 rows go to the 1st
    raw = pd.read_csv(gen.RAW_DIR / "expenses_raw.csv", dtype=str, keep_default_na=False)
    ts = raw[raw.txn_date.str.contains("23:59")].drop_duplicates("txn_id")
    assert len(ts) == 12
    got = fact.set_index("txn_id").loc[ts.txn_id, "txn_date"]
    exp = ts.set_index("txn_id").txn_date.str[:10]
    assert (got == exp).all()
    midnight = raw[raw.txn_date.str.contains(" 00:01")].drop_duplicates("txn_id")
    got2 = pd.to_datetime(fact.set_index("txn_id").loc[midnight.txn_id, "txn_date"])
    assert (got2.dt.day == 1).all()


def test_feb_28_not_leaked_into_march():
    ms = pd.read_csv(P / "monthly_summary.csv").set_index("month")
    gt = pd.read_csv(RAW / "ground_truth_monthly.csv").set_index("month")
    assert ms.loc["2025-02", "net_spend"] == pytest.approx(gt.loc["2025-02", "expected_net_spend"])
    assert ms.loc["2025-03", "net_spend"] == pytest.approx(gt.loc["2025-03", "expected_net_spend"])


def test_parse_date_formats():
    assert cc.parse_date("2025-01-31 23:59:00") == date(2025, 1, 31)
    assert cc.parse_date("28-Feb-2025") == date(2025, 2, 28)
    assert cc.parse_date("30/04/2025") == date(2025, 4, 30)
    assert cc.parse_date("31/02/2025") is None and cc.parse_date("garbage") is None


def test_parse_amount_formats():
    assert cc.parse_amount("₹1,250.50") == 1250.50
    assert cc.parse_amount("Rs. 99") == 99
    assert cc.parse_amount("-310.00") == -310
    assert cc.parse_amount("N/A") is None


# ---------------------------------------------------------------- data quality handling
def test_bad_rows_rejected_with_reasons():
    rej = pd.read_csv(P / "rejected_rows.csv")
    by = rej.reject_reason.value_counts().to_dict()
    assert by == {"duplicate_txn_id": 5, "invalid_date": 2, "invalid_amount": 1,
                  "outside_reporting_window": 1, "zero_amount": 1}


def test_no_duplicate_transactions(fact):
    assert fact.txn_id.is_unique


def test_pipeline_is_idempotent():
    before = (P / "fact_expense.csv").read_bytes()
    cc.run()
    assert (P / "fact_expense.csv").read_bytes() == before


# ---------------------------------------------------------------- budget breach logic (Python mirror of PL/SQL)
