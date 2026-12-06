# Project 9 - Personal Expense Tracker and Budget Dashboard

**Domain:** Banking and finance  |  **Stack:** Python (pandas) - Oracle SQL / PL/SQL - Power BI

## 1. Problem statement
Individuals (and students in particular) record expenses in apps, bank SMS and cash notes. The data is messy: categories are missing or spelled differently, refunds appear as negative or positive entries, the same payment is logged twice, and dates arrive in several formats. As a result nobody can answer simple questions reliably: *How much did I really spend in March? Which categories keep going over budget? Where does my money go?*

This project builds an end-to-end pipeline that (1) cleans and categorises raw expense records in Python, (2) stores them in an Oracle star schema, (3) checks every month against budgets with a PL/SQL package that flags breaches, and (4) presents monthly spend, category mix and budget health in a Power BI dashboard.

## 2. Scope and data
- Self-generated sample expense CSV (`python/generate_sample_data.py`, seed 42): 596 true transactions in calendar year 2025, plus 10 injected bad rows = 606 raw rows.
- Currency: INR. Reporting window: 1 Jan - 31 Dec 2025.
- An independent ground-truth file is produced *before* noise is added, so cleaning and totals can be verified against a true source.

## 3. Business rules
| Rule | Definition |
|---|---|
| Net spend | Sum of expenses minus refunds (`signed_amount`) |
| Refund | `txn_type = REFUND`; stored as positive amount, signed negative; also inferred when type is blank and amount < 0 |
| Month membership | Calendar date of the transaction (time of day ignored). SQL uses `txn_date >= month_start AND txn_date < ADD_MONTHS(month_start,1)` |
| Uncategorised | No given category and no keyword rule matched -> category `Uncategorised`, flagged `category_source = DEFAULT` |
| Budget status | `BREACH` if net spend > budget; `WARNING` if >= 90% of budget; else `OK` |
| Budgets | One monthly budget per category plus one overall monthly cap (₹26,000) |

## 4. KPI definitions
| # | KPI | Definition | Formula / source |
|---|---|---|---|
| 1 | Net Spend | Total spend after refunds | `SUM(signed_amount)` |
| 2 | Gross Spend | Total expenses before refunds | `SUM(amount) WHERE txn_type='EXPENSE'` |
| 3 | Refunds | Money returned | `SUM(amount) WHERE txn_type='REFUND'` |
| 4 | Refund Rate | Share of gross spend refunded | Refunds / Gross Spend |
| 5 | Monthly Net Spend | Net spend per calendar month (trend line) | grouped by `dim_date.month_start` |
| 6 | MoM Change % | Change versus previous month | (This - Prev) / Prev |
| 7 | Category Share % | Category net spend / total (pie chart) | `RATIO_TO_REPORT` |
| 8 | Budget Used % | Net spend / budget | per category-month and overall |
| 9 | Budget Breaches | Count of category-months or months with status BREACH | `budget_alert` table (PL/SQL) |
| 10 | Uncategorised % | Spend that could not be categorised / net spend | data-quality KPI |
| 11 | Avg Daily Spend | Net spend / days in period | |
| 12 | Month-end Transactions | Transactions dated on the last day of a month | boundary-test KPI |

## 4b. Acceptance criteria and where they are met
| Criterion (project sheet) | Evidence |
|---|---|
| Monthly totals match source | `docs/reconciliation_report.md` (12/12 months, 0.00 difference), pytest `test_monthly_totals_match_source_exactly`, Oracle test T1 |
| Budget breach flagged by PL/SQL | `sql/03_plsql_budget_check.sql` (`pkg_budget`), output table `budget_alert`, Oracle tests T13-T22 |
| Category pie and trend line in dashboard | Final report: `powerbi/Expense_Dashboard.pbix`. Chart inputs in `category_month_summary.csv`, `monthly_summary.csv` |

## 4c. Key test cases and where they are covered
See `docs/test_cases.md` (uncategorised expense, refund entries, month-end boundary dates, plus data-quality cases).
