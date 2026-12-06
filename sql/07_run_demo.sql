-- =====================================================================
-- 07_run_demo.sql  |  End-to-end run + proof of budget breach flagging
-- =====================================================================
SET SERVEROUTPUT ON SIZE UNLIMITED
SET LINESIZE 200 PAGESIZE 100

PROMPT === Running PL/SQL budget check for all months ===
EXEC pkg_budget.run_budget_check_all;
COMMIT;

PROMPT === Single-month example: December 2025 ===
EXEC pkg_budget.run_budget_check(DATE '2025-12-01');
COMMIT;

PROMPT === Alerts stored in BUDGET_ALERT ===
SELECT month_label, scope, category_name, budget_amount, actual_spend, overspend_amount, pct_used, status
  FROM vw_budget_alert_detail ORDER BY month_start, scope DESC, category_name;

PROMPT === Breach count by month ===
SELECT month_label, COUNT(*) AS breaches FROM vw_budget_alert_detail WHERE status = 'BREACH' GROUP BY month_label ORDER BY month_label;
