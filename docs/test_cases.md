# Test Case Matrix

Run Python tests: `python -m pytest python -v` (31 tests). Run Oracle tests: `@sql/06_validation_tests.sql` (22 tests, every row must read PASS).

| ID | Area | Test | Expected | Python test | Oracle test |
|---|---|---|---|---|---|
| TC01 | Acceptance | Monthly net spend vs independent source, 12 months | Difference 0.00 | `test_monthly_totals_match_source_exactly` | T1 |
| TC02 | Acceptance | Category x month totals vs source | No mismatch | `test_category_month_totals_match_source` | T2 |
| TC03 | Acceptance | Every transaction: id, date, category, type, amount equal truth | Exact | `test_every_transaction_matches_ground_truth` | T3 (count only) |
| TC04 | Refund | 6 refund rows, negative signed amount, net = gross - refunds | Holds each month | `test_refunds_reduce_spend` | T4, T5, T6 |
| TC05 | Refund | Refund with blank type inferred from negative sign | REFUND | `test_refund_type_inferred_from_negative_sign_when_type_blank` | T6 |
| TC06 | Uncategorised | Unknown payments kept under `Uncategorised` (DEFAULT), none NULL | 6 rows | `test_uncategorised_never_dropped_or_null` | T7, T8 |
| TC07 | Uncategorised | Blank category resolved by keyword rule when possible | 24 RULE / 6 DEFAULT | `test_blank_category_resolved_by_rules_when_possible` | T7 |
| TC08 | Uncategorised | Spelling variants mapped to 12 canonical names | Subset of canonical set | `test_category_spelling_variants_normalised` | T8 |
| TC09 | Month-end | 23:59 timestamp stays on its own day; 00:01 goes to the 1st | Correct month | `test_month_end_rows_stay_in_their_month` | T9, T11, T12 |
| TC10 | Month-end | Feb 28 does not leak into March | Totals equal truth | `test_feb_28_not_leaked_into_march` | T1 |
| TC11 | Month-end | Date parsing across 4 formats; impossible dates rejected | Parsed / None | `test_parse_date_formats` | T10 |
| TC12 | Data quality | Duplicates, bad dates/amounts, zero, out-of-window rows rejected with reasons | 5 duplicates, 2 bad dates, 1 each for amount, zero and reporting window | `test_bad_rows_rejected_with_reasons` | T3 (count only) |
| TC13 | Data quality | No duplicate txn_id; pipeline re-run is identical | Unique / identical | `test_no_duplicate_transactions`, `test_pipeline_is_idempotent` | UNIQUE constraint |
| TC14 | Budget | Status boundaries: 100.01 breach, 100 warning, 90 warning, 89.99 ok, zero/NULL budget ok | As listed | `test_status_rule` (9 cases) | T18-T22 |
| TC15 | Budget | Known breach: overall Dec 2025 = 30,677.63 vs 26,000 | BREACH | `test_expected_alerts_contain_known_breaches` | T17 |
| TC16 | Budget | PL/SQL alerts equal expected set (33 rows), none missing, none extra | 0 / 0 | `test_budget_alerts_agree_with_independent_ground_truth` | T13, T14, T15 |
| TC17 | Budget | PL/SQL procedure idempotent (second run, same rows) | Same count | - | T16 |
| TC18 | Consistency | PL/SQL threshold equals Python threshold (0.90) | Equal | `test_sql_threshold_matches_python` | - |
| TC19 | Consistency | Load script holds 596 fact, 144 budget, 12 overall rows | Counts equal | `test_sql_load_script_row_counts` | T3 (count only) |
| TC20 | Dashboard | Pie has all categories > 0; trend has 12 months; date table has 365 days | Holds | `test_dashboard_inputs_exist` | - |
