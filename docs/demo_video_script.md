# Optional live presentation outline

See demo/project-9-walkthrough.mp4 for the included browser walkthrough. This optional outline assumes Oracle and Power BI Desktop are available.

| Time | Show | Say |
|---|---|---|
| 0:00 | Title slide / README | Name, roll number, project title, one-sentence goal. |
| 0:30 | `docs/01_problem_statement_and_kpis.md` | The problem: messy expense data -> unreliable totals. List 3 KPIs. |
| 1:00 | `data/raw/expenses_raw.csv` in Excel | Point out blank categories, ₹ symbols, mixed dates, a refund, a duplicate. |
| 1:30 | Terminal: `python python/run_all.py` | Pipeline runs; show the 31 passing tests and the row flow (606 -> 596). |
| 2:15 | `docs/reconciliation_report.md` | Monthly totals match source for all 12 months. |
| 2:45 | SQL Developer: run 01, 02, 03, 05, then `07_run_demo.sql` | Star schema; PL/SQL flags breaches; show BUDGET_ALERT rows (e.g. Dec overall breach). |
| 3:30 | SQL Developer: run `06_validation_tests.sql` | "ALL 22 TESTS PASSED". |
| 3:50 | Power BI: Overview page | Slicers (month and category); trend line; category pie; drill from Month to Day. |
| 4:30 | Power BI: Budget page | Red breach rows match the PL/SQL alerts. Uncategorised and refund test cases. |
| 4:50 | `docs/insights_summary.md` | Three findings + one recommendation. |
| 5:00 | GitHub repo | Close. |
