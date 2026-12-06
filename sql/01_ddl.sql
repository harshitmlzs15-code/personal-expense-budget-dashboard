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

CREATE TABLE dim_date (
  date_key      NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,   -- YYYYMMDD
  full_date     DATE         NOT NULL CONSTRAINT uq_dim_date_full UNIQUE,
  year_num      NUMBER(4)    NOT NULL,
  quarter_num   NUMBER(1)    NOT NULL,
  month_num     NUMBER(2)    NOT NULL,
  month_name    VARCHAR2(3)  NOT NULL,
  month_start   DATE         NOT NULL,
  month_end     DATE         NOT NULL,
  day_of_month  NUMBER(2)    NOT NULL,
  day_name      VARCHAR2(3)  NOT NULL,
  is_month_end  CHAR(1)      NOT NULL CONSTRAINT ck_dd_month_end CHECK (is_month_end IN ('Y','N')),
  is_weekend    CHAR(1)      NOT NULL CONSTRAINT ck_dd_weekend CHECK (is_weekend IN ('Y','N'))
);

CREATE TABLE fact_expense (
  expense_id       NUMBER GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_fact_expense PRIMARY KEY,
  txn_id           VARCHAR2(20)  NOT NULL CONSTRAINT uq_fact_txn UNIQUE,      -- natural key: blocks duplicates
  date_key         NUMBER(8)     NOT NULL CONSTRAINT fk_fact_date REFERENCES dim_date (date_key),
  txn_date         DATE          NOT NULL,                                     -- calendar date, time part = 00:00
  category_id      NUMBER(3)     NOT NULL CONSTRAINT fk_fact_category REFERENCES dim_category (category_id),
  description      VARCHAR2(200),
  amount           NUMBER(12,2)  NOT NULL CONSTRAINT ck_fact_amount_pos CHECK (amount > 0),   -- magnitude only
  txn_type         VARCHAR2(7)   NOT NULL CONSTRAINT ck_fact_type CHECK (txn_type IN ('EXPENSE','REFUND')),
  payment_mode     VARCHAR2(20),
  category_source  VARCHAR2(7)   NOT NULL CONSTRAINT ck_fact_catsrc CHECK (category_source IN ('GIVEN','RULE','DEFAULT')),
  -- refunds reduce spend: derived once, used everywhere
  signed_amount    NUMBER(12,2) GENERATED ALWAYS AS (CASE WHEN txn_type = 'REFUND' THEN -amount ELSE amount END) VIRTUAL,
  CONSTRAINT ck_fact_date_trunc CHECK (txn_date = TRUNC(txn_date))
);
CREATE INDEX ix_fact_txn_date ON fact_expense (txn_date);
CREATE INDEX ix_fact_category ON fact_expense (category_id);

CREATE TABLE budget (
  budget_id      NUMBER GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_budget PRIMARY KEY,
  category_id    NUMBER(3)     NOT NULL CONSTRAINT fk_budget_category REFERENCES dim_category (category_id),
  month_start    DATE          NOT NULL CONSTRAINT ck_budget_month CHECK (month_start = TRUNC(month_start, 'MM')),
  budget_amount  NUMBER(12,2)  NOT NULL CONSTRAINT ck_budget_amt CHECK (budget_amount >= 0),
  CONSTRAINT uq_budget_cat_month UNIQUE (category_id, month_start)
);

CREATE TABLE budget_overall (
  month_start    DATE          CONSTRAINT pk_budget_overall PRIMARY KEY
                               CONSTRAINT ck_bo_month CHECK (month_start = TRUNC(month_start, 'MM')),
  budget_amount  NUMBER(12,2)  NOT NULL CONSTRAINT ck_bo_amt CHECK (budget_amount >= 0)
);

-- Output of the PL/SQL budget check (one row per breached / near-limit scope per month)
CREATE TABLE budget_alert (
  alert_id         NUMBER GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_budget_alert PRIMARY KEY,
  check_run_ts     TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
  month_start      DATE          NOT NULL,
  scope            VARCHAR2(8)   NOT NULL CONSTRAINT ck_alert_scope CHECK (scope IN ('CATEGORY','OVERALL')),
  category_id      NUMBER(3)     CONSTRAINT fk_alert_category REFERENCES dim_category (category_id),
  budget_amount    NUMBER(12,2)  NOT NULL,
  actual_spend     NUMBER(12,2)  NOT NULL,
  overspend_amount NUMBER(12,2)  NOT NULL,      -- actual - budget (negative = headroom left)
  pct_used         NUMBER(7,2),
  status           VARCHAR2(7)   NOT NULL CONSTRAINT ck_alert_status CHECK (status IN ('WARNING','BREACH')),
  CONSTRAINT ck_alert_scope_cat CHECK ((scope = 'OVERALL' AND category_id IS NULL) OR (scope = 'CATEGORY' AND category_id IS NOT NULL))
);
