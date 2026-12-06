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

