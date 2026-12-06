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

