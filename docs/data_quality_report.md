# Data Quality Report

Source file: `data/raw/expenses_raw.csv` (self-generated sample, calendar year 2025, deliberately messy). Cleaning code: `python/clean_categorise.py`.

## 1. Row flow

| Stage | Rows |
|---|---:|
| Raw rows read | 606 |
| Removed: duplicate txn_id | 5 |
| Rejected: invalid date | 2 |
| Rejected: invalid amount | 1 |
| Rejected: outside reporting window (2025) | 1 |
| Rejected: zero amount | 1 |
| **Clean rows loaded** | **596** |

Every removed row is kept in `data/processed/rejected_rows.csv` with its reason, so nothing disappears silently.

## 2. Issues found and how each was handled

| # | Issue | Count | Handling |
|---|---|---:|---|
| 1 | Exact duplicate transactions | 5 | First occurrence kept; duplicates logged. `UNIQUE(txn_id)` in Oracle blocks re-entry. |
| 2 | Blank / `NA` category | 31 (raw) | Keyword rules assign a category (24 rows, `category_source = RULE`); otherwise `Uncategorised` (6 rows, `DEFAULT`). |
| 3 | Category spelling / case variants (`food`, `FOOD & DINING`, `Bills`, `Fun`...) | 87 | Mapped to 12 canonical names with a synonym table. |
| 4 | Currency symbols and thousands separators (`₹1,250.00`, `Rs. 99`) | 48 | Stripped before numeric conversion. |
| 5 | Mixed date formats (`2025-01-31`, `31-Jan-2025`, `31/01/2025`, timestamps) | all rows | Parsed with an explicit format list; `dd/mm/yyyy` is treated as day-first (Indian convention). |
| 6 | Timestamps near midnight (23:59 / 00:01) | 23 | Time part dropped; calendar date decides the month, so month-end sales stay in their month. |
| 7 | Refund entries (negative amount and/or `Refund` type, or type missing) | 6 clean | Stored as positive magnitude + `txn_type = REFUND`; `signed_amount` is negative so refunds reduce spend. Type inferred from sign when blank. |
| 8 | Impossible / unparseable dates (`31/02/2025`, `not a date`) | 2 | Rejected, logged. |
| 9 | Non-numeric amount (`N/A`) | 1 | Rejected, logged. |
| 10 | Zero-amount entry | 1 | Rejected (no spend information). |
| 11 | Date outside calendar year 2025 | 1 | Rejected as out of scope; reporting window is a constant in the script. |

## 3. Key test-case coverage

| Test case from project sheet | Evidence |
|---|---|
| Uncategorised expense | 6 rows kept under `Uncategorised`, flagged `DEFAULT`; listed in `vw_uncategorised`. Never dropped, never NULL. |
| Refund entries | 6 refunds, all negative in `signed_amount`; monthly net = gross - refunds (tested). |
| Month-end boundary dates | 44 transactions fall on a month-end day; 12 carry a 23:59 timestamp and 11 a 00:01 next-month timestamp; all land in the correct month (tested). |

## 4. Validation

- Monthly totals reconcile to the independent source for all 12 months (`docs/reconciliation_report.md`).
- Automated Python tests: `python -m pytest python -v`.
- 22 Oracle tests (PASS/FAIL): `sql/06_validation_tests.sql`.

## 5. Rejected rows

| txn_id | date | description | amount | reason |
|---|---|---|---|---|
| TXN90005 | not a date | Garbled row | 250.0 | invalid_date |
| TXN90001 | 31/02/2025 | Impossible date entry | 500.0 | invalid_date |
| TXN90002 | 2025-03-14 | Amount missing entry | nan | invalid_amount |
| TXN90003 | 2024-12-31 | Last year's bill | 420.0 | outside_reporting_window |
| TXN90004 | 2025-05-09 | Zero amount entry | 0.0 | zero_amount |
| TXN00011 | 03-Jan-2025 | Zomato order | 309.18 | duplicate_txn_id |
| TXN00056 | 2025-02-23 | Zomato order | 394.58 | duplicate_txn_id |
| TXN00121 | 31/03/2025 | Canteen lunch | 62.21 | duplicate_txn_id |
| TXN00201 | 18-Apr-2025 | Ola auto | 41.22 | duplicate_txn_id |
| TXN00334 | 21-Jul-2025 | Stationery and books | 159.41 | duplicate_txn_id |
