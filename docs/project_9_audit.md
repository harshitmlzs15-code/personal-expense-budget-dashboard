# Project 9 submission audit

Source: Sheet1, Excel row 10, project number 9. The review covers the supplied 2025 sample.

| Requirement | Evidence in this ZIP | Status |
|---|---|---|
| Problem statement and KPI definitions | docs/01_problem_statement_and_kpis.md | Present |
| ER or star-schema diagram | docs/er_star_schema.png and sql/01_ddl.sql | Present |
| Sample expense CSV and Python categorisation | data/raw/expenses_raw.csv and python/clean_categorise.py | Rebuilt and tested |
| Reconcile monthly totals | docs/reconciliation_report.md compares source, Python and SQLite | 12/12 exact |
| Uncategorised expenses | Six retained DEFAULT transactions, ₹3,144.21 | Python test passed |
| Refund entries | Six refunds, ₹4,818.00 subtracted from gross | Python test passed |
| Month-end boundaries | Late-night and early-morning samples, February/March split | Python tests passed |
| Oracle DDL, load, queries, views | sql/01 through sql/06, with sql/07 for the demo | Verified in oracle_verification.log; 22 tests passed |
| Budget breach flagged by PL/SQL | pkg_budget, 22 validation cases and sql/00_verify.sql | Oracle verified all 33 expected alerts, including the December overall breach of ₹4,677.63 |
| Power BI monthly spend, pie, trend, slicers and drill-down in a PBIX | powerbi/Expense_Dashboard.pbix | Final uploaded report verified structurally: category donut, calendar-day net-spend line, three KPI cards, two slicers and a budget-status table. The line has one time-axis field; the earlier month-to-day drill hierarchy is absent. |
| Data-quality report and insights | docs/data_quality_report.md and docs/insights_summary.md | Rebuilt |
| README | README.md | Updated |
| GitHub repository | harshitmlzs15-code/personal-expense-budget-dashboard | Public repository verified |
| Demo video | demo/project-9-walkthrough.mp4 | Narrated browser walkthrough and monthly reconciliation |

## Corrections

The Oracle orphan-category test now uses an explicit join. The January month-end test compares against the original source amount. An incomplete run can no longer claim all Oracle tests passed. The rejected-row log retains malformed input dates for diagnosis. The Python test now compares the complete expected alert set, including overall caps. Reports distinguish predicted exceptions from observed PL/SQL output.
