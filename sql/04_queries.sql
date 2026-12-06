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

