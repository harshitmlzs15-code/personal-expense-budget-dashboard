-- =====================================================================
-- 05_views.sql  |  Reporting views (Power BI can connect to these directly)
-- Requires 01_ddl.sql, 02_load_data.sql, 03_plsql_budget_check.sql
-- =====================================================================
CREATE OR REPLACE VIEW vw_dim_month AS
SELECT DISTINCT month_start, year_num, month_num, month_name, TO_CHAR(month_start, 'YYYY-MM') AS month_label
  FROM dim_date;

CREATE OR REPLACE VIEW vw_expense_detail AS
SELECT f.expense_id, f.txn_id, f.txn_date, f.date_key, c.category_name, c.is_essential, f.description,
       f.amount, f.txn_type, f.signed_amount, f.payment_mode, f.category_source
  FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id;

CREATE OR REPLACE VIEW vw_monthly_spend AS
SELECT TO_CHAR(d.month_start, 'YYYY-MM') AS month_label, d.month_start,
       NVL(SUM(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount END), 0) AS gross_spend,
       NVL(SUM(CASE WHEN f.txn_type = 'REFUND'  THEN f.amount END), 0) AS refunds,
       NVL(SUM(f.signed_amount), 0)                                    AS net_spend,
       COUNT(f.expense_id)                                             AS txn_count
  FROM dim_date d LEFT JOIN fact_expense f ON f.date_key = d.date_key
 GROUP BY d.month_start;

CREATE OR REPLACE VIEW vw_category_month AS
SELECT b.month_start, TO_CHAR(b.month_start, 'YYYY-MM') AS month_label, c.category_id, c.category_name,
       b.budget_amount,
       NVL(SUM(f.signed_amount), 0) AS actual_spend,
       b.budget_amount - NVL(SUM(f.signed_amount), 0) AS headroom,
       CASE WHEN b.budget_amount > 0 THEN ROUND(NVL(SUM(f.signed_amount), 0) / b.budget_amount * 100, 2) END AS pct_used,
       pkg_budget.budget_status(NVL(SUM(f.signed_amount), 0), b.budget_amount) AS status
  FROM budget b
  JOIN dim_category c ON c.category_id = b.category_id
  LEFT JOIN fact_expense f ON f.category_id = b.category_id
                          AND f.txn_date >= b.month_start AND f.txn_date < ADD_MONTHS(b.month_start, 1)
 GROUP BY b.month_start, c.category_id, c.category_name, b.budget_amount;

CREATE OR REPLACE VIEW vw_budget_overall AS
SELECT o.month_start, TO_CHAR(o.month_start, 'YYYY-MM') AS month_label, o.budget_amount,
       NVL(m.net_spend, 0) AS actual_spend, o.budget_amount - NVL(m.net_spend, 0) AS headroom,
       pkg_budget.budget_status(NVL(m.net_spend, 0), o.budget_amount) AS status
  FROM budget_overall o LEFT JOIN vw_monthly_spend m ON m.month_start = o.month_start;

CREATE OR REPLACE VIEW vw_budget_alert_detail AS
SELECT a.alert_id, a.month_start, TO_CHAR(a.month_start, 'YYYY-MM') AS month_label, a.scope,
       NVL(c.category_name, 'ALL') AS category_name, a.budget_amount, a.actual_spend,
       a.overspend_amount, a.pct_used, a.status, a.check_run_ts
  FROM budget_alert a LEFT JOIN dim_category c ON c.category_id = a.category_id;

CREATE OR REPLACE VIEW vw_uncategorised AS
SELECT f.txn_id, f.txn_date, f.description, f.amount, f.payment_mode
  FROM fact_expense f JOIN dim_category c ON c.category_id = f.category_id
 WHERE c.category_name = 'Uncategorised';

CREATE OR REPLACE VIEW vw_month_end_transactions AS
SELECT d.full_date, TO_CHAR(d.month_start, 'YYYY-MM') AS month_label, f.txn_id, f.description, f.signed_amount
  FROM fact_expense f JOIN dim_date d ON d.date_key = f.date_key
 WHERE d.is_month_end = 'Y';
