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
