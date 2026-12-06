-- =====================================================================
-- 01_ddl.sql  |  Personal Expense Tracker and Budget Dashboard
-- Oracle 12c+. Run as your own schema user.
-- Star schema: fact_expense + dim_category + dim_date (+ budget tables)
-- =====================================================================
-- Re-runnable: drop in dependency order, ignoring "table does not exist"
BEGIN
  FOR t IN (SELECT column_value AS n FROM TABLE(sys.odcivarchar2list(
              'BUDGET_ALERT','BUDGET_OVERALL','BUDGET','FACT_EXPENSE','DIM_DATE','DIM_CATEGORY'))) LOOP
    BEGIN EXECUTE IMMEDIATE 'DROP TABLE ' || t.n || ' CASCADE CONSTRAINTS PURGE';
    EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
  END LOOP;
END;
/

CREATE TABLE dim_category (
  category_id    NUMBER(3)     CONSTRAINT pk_dim_category PRIMARY KEY,
  category_name  VARCHAR2(40)  NOT NULL CONSTRAINT uq_category_name UNIQUE,
  is_essential   CHAR(1)       DEFAULT 'N' NOT NULL CONSTRAINT ck_cat_essential CHECK (is_essential IN ('Y','N'))
);

