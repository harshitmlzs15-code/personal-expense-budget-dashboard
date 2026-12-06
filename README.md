# Personal Expense Tracker and Budget Dashboard

Harshit Yadav · ABES Engineering College · Project 9 · Banking and finance

Python cleans and categorises 2025 sample expenses, an Oracle PL/SQL package checks monthly budgets, and the Power BI project shows when and where the money was spent.

[Narrated demo](demo/project-9-walkthrough.mp4) · [Requirement audit](docs/project_9_audit.md) · [Power BI instructions](docs/powerbi_build_guide.md)

**Verification status:** The included oracle_verification.log records all 22 Oracle tests passing. The final report [Expense_Dashboard.pbix](powerbi/Expense_Dashboard.pbix) includes an embedded model, net spend, refund and transaction cards, a category donut, a calendar-day spending trend, category and month slicers, and a budget-status table.

## Results

| Measure | Verified sample result |
|---|---:|
| Raw / accepted records | 606 / 596 |
| Duplicate / other rejected rows | 5 / 5 |
| Gross expenses | ₹296,576.53 |
| Refunds | ₹4,818.00 across 6 records |
| Net spend | ₹291,758.53 |
| Months reconciled to source | 12 of 12 with ₹0.00 difference |
| Expected budget exceptions | 22 breaches and 11 warnings across category and overall budgets |

December exceeded the ₹26,000 overall budget by ₹4,677.63. March also exceeded the cap. Six uncategorised transactions remain in the total. [Monthly reconciliation](docs/reconciliation_report.md) · [Insights](docs/insights_summary.md)

## Run

1. Open **demo/dashboard.html** in a browser. Click a month on the trend to see individual days, or choose a category to inspect transactions.
2. From the project root, run the commands below to regenerate the sample CSVs, reports, SQL, Power BI source and browser preview. To clean your own edited raw CSV separately, run python/clean_categorise.py directly.
3. In SQLcl or SQL*Plus, connect to a dedicated project schema and run **@sql/00_verify.sql** from the project root. It rebuilds the project tables, runs the PL/SQL package, checks all 22 assertions and writes oracle_verification.log. Expected December result is OVERALL / 30,677.63 / 26,000 / BREACH.
4. Open **powerbi/Expense_Dashboard.pbix** for the submitted one-page report. The adjacent PBIP is a separate three-page project source.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python python/run_all.py

## Design and evidence

Refunds have a positive magnitude and a negative signed amount. The reporting window uses calendar dates. Unmatched descriptions receive the Uncategorised label. The budget check flags a warning at 90–100% and a breach above 100% for positive budgets. The generator saves ground truth before introducing noise.

[Problem and KPIs](docs/01_problem_statement_and_kpis.md) · [Schema diagram](docs/er_star_schema.png) · [Data quality](docs/data_quality_report.md) · [Test cases](docs/test_cases.md)

## GitHub repository

[Open the private Project 9 repository](https://github.com/harshitmlzs15-code/personal-expense-budget-dashboard). Give your examiner access before sharing the URL.
