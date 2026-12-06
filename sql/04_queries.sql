-- =====================================================================
-- 04_queries.sql  |  Analysis queries (joins, GROUP BY, window functions)
-- All queries use net spend = SUM(signed_amount) so refunds reduce spend.
-- Month filter pattern: txn_date >= month_start AND txn_date < next month_start
-- =====================================================================

-- Q1. Monthly totals (reconciliation query): gross, refunds, net
SELECT TO_CHAR(d.month_start, 'YYYY-MM')                                   AS month_label,
       SUM(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount ELSE 0 END)      AS gross_spend,
       SUM(CASE WHEN f.txn_type = 'REFUND'  THEN f.amount ELSE 0 END)      AS refunds,
       SUM(f.signed_amount)                                                AS net_spend,
       COUNT(*)                                                            AS txn_count
  FROM fact_expense f
  JOIN dim_date d ON d.date_key = f.date_key
 GROUP BY d.month_start
 ORDER BY d.month_start;

-- Q2. Month-over-month change and year-to-date running total (window functions)
SELECT month_label, net_spend,
       net_spend - LAG(net_spend) OVER (ORDER BY month_label)                          AS mom_change,
       ROUND((net_spend / NULLIF(LAG(net_spend) OVER (ORDER BY month_label), 0) - 1) * 100, 2) AS mom_pct,
       SUM(net_spend) OVER (ORDER BY month_label ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ytd_net_spend,
       ROUND(AVG(net_spend) OVER (ORDER BY month_label ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
  FROM (SELECT TO_CHAR(d.month_start, 'YYYY-MM') AS month_label, SUM(f.signed_amount) AS net_spend
          FROM fact_expense f JOIN dim_date d ON d.date_key = f.date_key
         GROUP BY d.month_start)
 ORDER BY month_label;

-- Q3. Category share of total net spend (for the pie chart) - RATIO_TO_REPORT
SELECT c.category_name,
       SUM(f.signed_amount)                                             AS net_spend,
       ROUND(RATIO_TO_REPORT(SUM(f.signed_amount)) OVER () * 100, 2)    AS pct_of_total
  FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id
 GROUP BY c.category_name
 ORDER BY net_spend DESC;

-- Q4. Top 3 categories per month (RANK inside each month)
SELECT * FROM (
  SELECT TO_CHAR(d.month_start, 'YYYY-MM') AS month_label, c.category_name, SUM(f.signed_amount) AS net_spend,
         RANK() OVER (PARTITION BY d.month_start ORDER BY SUM(f.signed_amount) DESC) AS rnk
    FROM fact_expense f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_category c ON c.category_id = f.category_id
   GROUP BY d.month_start, c.category_name)
 WHERE rnk <= 3
 ORDER BY month_label, rnk;

-- Q5. Five largest single expenses
SELECT * FROM (
  SELECT f.txn_date, f.description, c.category_name, f.amount
    FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id
   WHERE f.txn_type = 'EXPENSE'
   ORDER BY f.amount DESC)
 WHERE ROWNUM <= 5;

-- Q6. Refund entries and their effect on each month
SELECT f.txn_date, f.description, c.category_name, f.amount AS refund_amount,
       SUM(f.amount) OVER (PARTITION BY TRUNC(f.txn_date, 'MM')) AS refunds_in_month
  FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id
 WHERE f.txn_type = 'REFUND'
 ORDER BY f.txn_date;

-- Q7. Uncategorised expenses (needs manual review) and how much money they hide
SELECT f.txn_id, f.txn_date, f.description, f.amount
  FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id
 WHERE c.category_name = 'Uncategorised'
 ORDER BY f.txn_date;

-- Q8. Month-end boundary check: transactions on the last day of each month, with their month
SELECT d.month_label, d.full_date, COUNT(*) AS txns, SUM(f.signed_amount) AS net_on_last_day
  FROM fact_expense f
  JOIN (SELECT date_key, full_date, TO_CHAR(month_start, 'YYYY-MM') AS month_label, is_month_end FROM dim_date) d
    ON d.date_key = f.date_key
 WHERE d.is_month_end = 'Y'
 GROUP BY d.month_label, d.full_date
 ORDER BY d.full_date;

-- Q9. Weekday vs weekend spending and average daily spend
SELECT d.is_weekend, COUNT(DISTINCT d.full_date) AS days_with_spend, SUM(f.signed_amount) AS net_spend,
       ROUND(SUM(f.signed_amount) / COUNT(DISTINCT d.full_date), 2) AS avg_per_spending_day
  FROM fact_expense f JOIN dim_date d ON d.date_key = f.date_key
 GROUP BY d.is_weekend;

-- Q10. Payment mode split
SELECT payment_mode, COUNT(*) AS txns, SUM(signed_amount) AS net_spend,
       ROUND(RATIO_TO_REPORT(SUM(signed_amount)) OVER () * 100, 2) AS pct
  FROM fact_expense GROUP BY payment_mode ORDER BY net_spend DESC;

-- Q11. Budget vs actual for every category and month (uses the PL/SQL status function)
SELECT TO_CHAR(b.month_start, 'YYYY-MM') AS month_label, c.category_name, b.budget_amount,
       NVL(SUM(f.signed_amount), 0) AS actual_spend,
       b.budget_amount - NVL(SUM(f.signed_amount), 0) AS headroom,
       pkg_budget.budget_status(NVL(SUM(f.signed_amount), 0), b.budget_amount) AS status
  FROM budget b
  JOIN dim_category c ON c.category_id = b.category_id
  LEFT JOIN fact_expense f ON f.category_id = b.category_id
                          AND f.txn_date >= b.month_start AND f.txn_date < ADD_MONTHS(b.month_start, 1)
 GROUP BY b.month_start, c.category_name, b.budget_amount
 ORDER BY b.month_start, c.category_name;

-- Q12. Budget alerts raised by the PL/SQL check (run 07_run_demo.sql first)
SELECT TO_CHAR(a.month_start, 'YYYY-MM') AS month_label, a.scope, NVL(c.category_name, 'ALL') AS category,
       a.budget_amount, a.actual_spend, a.overspend_amount, a.pct_used, a.status
  FROM budget_alert a LEFT JOIN dim_category c ON c.category_id = a.category_id
 ORDER BY a.month_start, a.scope DESC, c.category_name;
