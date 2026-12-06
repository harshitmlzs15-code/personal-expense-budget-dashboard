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

