-- =====================================================================
-- 03_plsql_budget_check.sql  |  PL/SQL budget check (acceptance: "budget breach flagged by PL/SQL")
--
-- Rules (must match python/clean_categorise.py -> status_for):
--   net spend  = SUM(signed_amount)  (expenses minus refunds)
--   BREACH     = net spend  > budget
--   WARNING    = net spend >= 90% of budget (and not a breach)
--   OK         = otherwise (not stored in budget_alert)
-- Month membership uses  txn_date >= month_start AND txn_date < ADD_MONTHS(month_start,1)
-- so month-end dates (28/29/30/31) can never leak into the next month.
-- The procedures do NOT commit; the caller commits (see 07_run_demo.sql).
-- =====================================================================
CREATE OR REPLACE PACKAGE pkg_budget AS
  c_warning_threshold CONSTANT NUMBER := 0.90;

  -- Net spend (expenses - refunds) for a month; optional category filter
  FUNCTION get_net_spend (p_month_start IN DATE, p_category_id IN NUMBER DEFAULT NULL) RETURN NUMBER;

  -- Pure status rule: 'OK' | 'WARNING' | 'BREACH'
  FUNCTION budget_status (p_actual IN NUMBER, p_budget IN NUMBER) RETURN VARCHAR2 DETERMINISTIC;

  -- Re-computes alerts for one month (idempotent: deletes that month's alerts first)
  PROCEDURE run_budget_check (p_month IN DATE);

  -- Runs the check for every month that has a budget
  PROCEDURE run_budget_check_all;
END pkg_budget;
/

CREATE OR REPLACE PACKAGE BODY pkg_budget AS

  FUNCTION get_net_spend (p_month_start IN DATE, p_category_id IN NUMBER DEFAULT NULL) RETURN NUMBER IS
    v_total NUMBER;
  BEGIN
    SELECT NVL(SUM(f.signed_amount), 0)
      INTO v_total
      FROM fact_expense f
     WHERE f.txn_date >= TRUNC(p_month_start, 'MM')
       AND f.txn_date <  ADD_MONTHS(TRUNC(p_month_start, 'MM'), 1)
       AND (p_category_id IS NULL OR f.category_id = p_category_id);
    RETURN v_total;
  END get_net_spend;

  FUNCTION budget_status (p_actual IN NUMBER, p_budget IN NUMBER) RETURN VARCHAR2 DETERMINISTIC IS
  BEGIN
    IF p_budget IS NULL OR p_budget <= 0 THEN RETURN 'OK'; END IF;      -- no meaningful budget
    IF p_actual > p_budget THEN RETURN 'BREACH'; END IF;
    IF p_actual >= c_warning_threshold * p_budget THEN RETURN 'WARNING'; END IF;
    RETURN 'OK';
  END budget_status;

  PROCEDURE run_budget_check (p_month IN DATE) IS
    v_month    DATE := TRUNC(p_month, 'MM');
    v_budgets  NUMBER;
    v_status   VARCHAR2(7);
    v_overall  NUMBER;
    v_actual   NUMBER;
  BEGIN
    SELECT COUNT(*) INTO v_budgets FROM budget WHERE month_start = v_month;
    IF v_budgets = 0 THEN
      RAISE_APPLICATION_ERROR(-20001, 'No budget defined for month ' || TO_CHAR(v_month, 'YYYY-MM'));
    END IF;

    DELETE FROM budget_alert WHERE month_start = v_month;               -- idempotent re-run

    -- 1) category level (single set-based pass; categories with no spend count as 0)
    FOR r IN (SELECT b.category_id, c.category_name, b.budget_amount,
                     NVL(SUM(f.signed_amount), 0) AS actual_spend
                FROM budget b
                JOIN dim_category c ON c.category_id = b.category_id
                LEFT JOIN fact_expense f
                       ON f.category_id = b.category_id
                      AND f.txn_date >= v_month
                      AND f.txn_date <  ADD_MONTHS(v_month, 1)
               WHERE b.month_start = v_month
               GROUP BY b.category_id, c.category_name, b.budget_amount
               ORDER BY b.category_id) LOOP
      v_status := budget_status(r.actual_spend, r.budget_amount);
      IF v_status <> 'OK' THEN
        INSERT INTO budget_alert (month_start, scope, category_id, budget_amount, actual_spend,
                                  overspend_amount, pct_used, status)
        VALUES (v_month, 'CATEGORY', r.category_id, r.budget_amount, r.actual_spend,
                r.actual_spend - r.budget_amount,
                ROUND(r.actual_spend / r.budget_amount * 100, 2), v_status);
        DBMS_OUTPUT.PUT_LINE(TO_CHAR(v_month, 'YYYY-MM') || ' ' || RPAD(v_status, 7) || ' ' ||
                             RPAD(r.category_name, 16) || ' spent ' || TO_CHAR(r.actual_spend, 'FM99990.00') ||
                             ' / budget ' || TO_CHAR(r.budget_amount, 'FM99990.00'));
      END IF;
    END LOOP;

    -- 2) overall monthly cap
    BEGIN
      SELECT budget_amount INTO v_overall FROM budget_overall WHERE month_start = v_month;
      v_actual := get_net_spend(v_month);
      v_status := budget_status(v_actual, v_overall);
      IF v_status <> 'OK' THEN
        INSERT INTO budget_alert (month_start, scope, category_id, budget_amount, actual_spend,
                                  overspend_amount, pct_used, status)
        VALUES (v_month, 'OVERALL', NULL, v_overall, v_actual, v_actual - v_overall,
                ROUND(v_actual / v_overall * 100, 2), v_status);
        DBMS_OUTPUT.PUT_LINE(TO_CHAR(v_month, 'YYYY-MM') || ' ' || RPAD(v_status, 7) || ' OVERALL          spent ' ||
                             TO_CHAR(v_actual, 'FM99990.00') || ' / budget ' || TO_CHAR(v_overall, 'FM99990.00'));
      END IF;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        DBMS_OUTPUT.PUT_LINE(TO_CHAR(v_month, 'YYYY-MM') || ' no overall budget defined - skipped overall check');
    END;
  END run_budget_check;

  PROCEDURE run_budget_check_all IS
  BEGIN
    FOR m IN (SELECT DISTINCT month_start FROM budget ORDER BY month_start) LOOP
      run_budget_check(m.month_start);
    END LOOP;
  END run_budget_check_all;

END pkg_budget;
/
SHOW ERRORS PACKAGE pkg_budget
SHOW ERRORS PACKAGE BODY pkg_budget
