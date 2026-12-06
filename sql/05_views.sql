-- =====================================================================
-- 05_views.sql  |  Reporting views (Power BI can connect to these directly)
-- Requires 01_ddl.sql, 02_load_data.sql, 03_plsql_budget_check.sql
-- =====================================================================
CREATE OR REPLACE VIEW vw_dim_month AS
SELECT DISTINCT month_start, year_num, month_num, month_name, TO_CHAR(month_start, 'YYYY-MM') AS month_label
  FROM dim_date;

