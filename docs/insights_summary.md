# Insights Summary - calendar year 2025

Net spend for the year: **₹291,758.53** (gross ₹296,576.53 minus refunds ₹4,818.00); average **₹24,313.21** per month across 596 transactions.

## Insight 1 - Three categories drive about 70% of spending
Rent & Housing (30.8%), Food & Dining (25.4%) and Shopping (13.7%) together take 69.9% of net spend. Rent is fixed, so the controllable levers are food delivery/dining and shopping.

## Insight 2 - Spending is flat except for one seasonal spike
Monthly net spend stays between ₹21,453.95 (2025-01) and about ₹27,000, then jumps to **₹30,677.63 in 2025-12** because Shopping, Travel and Food & Dining all exceeded their budgets in that month. The overall ₹26,000 cap was breached in 2 months (2025-03, 2025-12).

## Insight 3 - Budget breaches concentrate in variable and 'unknown' spend
The Python reference calculation predicts 22 breaches and 11 warnings. Category breaches by count: Uncategorised (5), Shopping (4), Food & Dining (4), Transport (4), Health (1), Subscriptions (1), Travel (1). Fixed costs (rent, utilities) never breached, so variable categories are where a budget helps.

## Insight 4 - Uncategorised spend is small but keeps breaching its limit
6 transactions worth ₹3,144.21 (1.1% of spend) could not be categorised (generic UPI transfers, cash withdrawals). Because the Uncategorised budget is only ₹500, it was breached in 5 of 12 months. Adding a note at the time of payment would remove this blind spot.

## Insight 5 - Refunds recovered money, mostly from shopping
6 refunds returned ₹4,818.00; Shopping accounts for ₹3,648.00 of it. Two refunds were posted on a month-end date (30 June, 30 September), which is why refund handling and month-end boundaries were tested explicitly.

## Other observations
- Weekday vs weekend: weekends carry 31% of gross spend against 29% of days (2 of 7), so daily spend is only slightly higher at weekends.
- Payment mode: UPI is the largest channel (58% of net spend), followed by NetBanking (15%).

## Recommendations

1. Set a Food & Dining and Shopping alert at 90% of budget (already implemented as WARNING in `pkg_budget`).
2. Plan a travel/shopping buffer for December instead of absorbing it from the monthly budget.
3. Record a description for every UPI transfer so fewer items fall into Uncategorised.

*All figures in this file are computed from `data/processed/fact_expense.csv`; sample data is self-generated for demonstration.*
