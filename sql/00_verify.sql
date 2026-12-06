-- From SQL*Plus or SQLcl in a dedicated project schema: @sql/00_verify.sql
-- Rebuilds the project tables. The log is written in the current directory.
WHENEVER OSERROR EXIT FAILURE
WHENEVER SQLERROR EXIT FAILURE ROLLBACK
SET SQLBLANKLINES ON
SET DEFINE OFF
SET SERVEROUTPUT ON SIZE UNLIMITED
SPOOL oracle_verification.log
@@01_ddl.sql
@@02_load_data.sql
@@03_plsql_budget_check.sql
@@05_views.sql
@@07_run_demo.sql
@@06_validation_tests.sql
DECLARE
  n_pass NUMBER;
  n_total NUMBER;
BEGIN
  SELECT COUNT(DISTINCT CASE WHEN result='PASS' THEN test_no END), COUNT(*)
    INTO n_pass, n_total FROM test_result;
  IF n_pass <> 22 OR n_total <> 22 THEN
    RAISE_APPLICATION_ERROR(-20009, 'One or more of the 22 validation tests failed or was skipped.');
  END IF;
END;
/
@@04_queries.sql
SPOOL OFF
