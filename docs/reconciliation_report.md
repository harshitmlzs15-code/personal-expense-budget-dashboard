# Monthly Totals Reconciliation

Source = independent ground truth generated before noise injection (duplicates, bad rows, mixed formats).
Python = pandas on cleaned data. SQL = GROUP BY on the cleaned fact table (SQLite mirror of Oracle Q1).

| Month | Source net | Python net | SQL net | Diff (Py) | Diff (SQL) | Status |
|---|---:|---:|---:|---:|---:|---|
| 2025-01 | 21,453.95 | 21,453.95 | 21,453.95 | 0.00 | 0.00 | MATCH |
| 2025-02 | 25,204.26 | 25,204.26 | 25,204.26 | 0.00 | 0.00 | MATCH |
| 2025-03 | 27,122.45 | 27,122.45 | 27,122.45 | 0.00 | 0.00 | MATCH |
| 2025-04 | 23,042.65 | 23,042.65 | 23,042.65 | 0.00 | 0.00 | MATCH |
| 2025-05 | 24,387.95 | 24,387.95 | 24,387.95 | 0.00 | 0.00 | MATCH |
| 2025-06 | 21,547.06 | 21,547.06 | 21,547.06 | 0.00 | 0.00 | MATCH |
| 2025-07 | 22,555.73 | 22,555.73 | 22,555.73 | 0.00 | 0.00 | MATCH |
| 2025-08 | 24,076.55 | 24,076.55 | 24,076.55 | 0.00 | 0.00 | MATCH |
| 2025-09 | 23,901.21 | 23,901.21 | 23,901.21 | 0.00 | 0.00 | MATCH |
| 2025-10 | 24,997.63 | 24,997.63 | 24,997.63 | 0.00 | 0.00 | MATCH |
| 2025-11 | 22,791.46 | 22,791.46 | 22,791.46 | 0.00 | 0.00 | MATCH |
| 2025-12 | 30,677.63 | 30,677.63 | 30,677.63 | 0.00 | 0.00 | MATCH |

**Annual total** - source 291,758.53, Python 291,758.53, SQL 291,758.53.
**Result: ALL 12 MONTHS MATCH (tolerance 0.00)**
