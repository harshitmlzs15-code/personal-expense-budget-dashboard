"""
reconcile.py
------------
Three-way reconciliation of MONTHLY TOTALS (acceptance criterion: "Monthly totals match source"):
  1. SOURCE   - ground_truth_monthly.csv (computed by the generator before any noise was injected)
  2. PYTHON   - pandas aggregation of the cleaned fact table
  3. SQL      - the same GROUP BY logic executed with SQLite on fact_expense.csv
                (SQLite mirrors the Oracle query in sql/04_queries.sql Q1; the Oracle run is
                 proven by sql/06_validation_tests.sql, test T1)
Writes docs/reconciliation_report.md and returns the comparison DataFrame.
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P, RAW, DOCS = ROOT / "data" / "processed", ROOT / "data" / "raw", ROOT / "docs"


def sqlite_monthly():
    fact = pd.read_csv(P / "fact_expense.csv")
    con = sqlite3.connect(":memory:")
    fact.to_sql("fact_expense", con, index=False)
    sql = """SELECT substr(txn_date,1,7) AS month, ROUND(SUM(signed_amount),2) AS sql_net
               FROM fact_expense GROUP BY substr(txn_date,1,7) ORDER BY 1"""
    return pd.read_sql_query(sql, con)


def reconcile():
    src = pd.read_csv(RAW / "ground_truth_monthly.csv")
    py = pd.read_csv(P / "monthly_summary.csv")[["month", "net_spend"]].rename(columns={"net_spend": "python_net"})
    sq = sqlite_monthly()
    df = src.merge(py, on="month", how="outer").merge(sq, on="month", how="outer")
    df = df.rename(columns={"expected_net_spend": "source_net"})
    df["diff_python"] = (df["python_net"] - df["source_net"]).round(2)
    df["diff_sql"] = (df["sql_net"] - df["source_net"]).round(2)
    df["status"] = ((df["diff_python"].abs() < 0.005) & (df["diff_sql"].abs() < 0.005)).map({True: "MATCH", False: "MISMATCH"})
    return df


def write_report(df):
    DOCS.mkdir(exist_ok=True)
    lines = ["# Monthly Totals Reconciliation", "",
             "Source = independent ground truth generated before noise injection (duplicates, bad rows, mixed formats).",
             "Python = pandas on cleaned data. SQL = GROUP BY on the cleaned fact table (SQLite mirror of Oracle Q1).", "",
             "| Month | Source net | Python net | SQL net | Diff (Py) | Diff (SQL) | Status |", "|---|---:|---:|---:|---:|---:|---|"]
    for r in df.itertuples():
        lines.append(f"| {r.month} | {r.source_net:,.2f} | {r.python_net:,.2f} | {r.sql_net:,.2f} | {r.diff_python:.2f} | {r.diff_sql:.2f} | {r.status} |")
    tot = df[["source_net", "python_net", "sql_net"]].sum().round(2)
    lines += ["", f"**Annual total** - source {tot.source_net:,.2f}, Python {tot.python_net:,.2f}, SQL {tot.sql_net:,.2f}.",
              f"**Result: {'ALL 12 MONTHS MATCH (tolerance 0.00)' if (df.status == 'MATCH').all() else 'MISMATCH FOUND'}**", ""]
    (DOCS / "reconciliation_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    d = reconcile()
    write_report(d)
    print(d.to_string(index=False))
