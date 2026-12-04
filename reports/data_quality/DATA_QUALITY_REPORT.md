# Data quality report

Generated: 2026-12-04T03:58:06.765338+00:00

Source: local Home Credit competition files. This is an offline source-data
validation report; it does not establish target horizon or regulatory PD.

| Check | Result |
|---|---|
| application_train.csv: required columns | PASS |
| application_train.csv: column schema matches manifest | PASS |
| application_train.csv: row count matches manifest | PASS |
| application_test.csv: required columns | PASS |
| application_test.csv: column schema matches manifest | PASS |
| application_test.csv: row count matches manifest | PASS |
| bureau.csv: required columns | PASS |
| bureau.csv: column schema matches manifest | PASS |
| bureau.csv: row count matches manifest | PASS |
| bureau_balance.csv: required columns | PASS |
| bureau_balance.csv: column schema matches manifest | PASS |
| bureau_balance.csv: row count matches manifest | PASS |
| previous_application.csv: required columns | PASS |
| previous_application.csv: column schema matches manifest | PASS |
| previous_application.csv: row count matches manifest | PASS |
| POS_CASH_balance.csv: required columns | PASS |
| POS_CASH_balance.csv: column schema matches manifest | PASS |
| POS_CASH_balance.csv: row count matches manifest | PASS |
| installments_payments.csv: required columns | PASS |
| installments_payments.csv: column schema matches manifest | PASS |
| installments_payments.csv: row count matches manifest | PASS |
| credit_card_balance.csv: required columns | PASS |
| credit_card_balance.csv: column schema matches manifest | PASS |
| credit_card_balance.csv: row count matches manifest | PASS |
| application_train applicant IDs unique | PASS |
| application_test applicant IDs unique | PASS |
| bureau contract IDs unique | PASS |
| bureau balance composite key unique | PASS |
| previous application IDs unique | PASS |
| POS applicant/contract/month key unique | PASS |
| credit-card applicant/contract/month key unique | PASS |
| training target is binary | PASS |
| training and competition-test applicant IDs disjoint | PASS |
| bureau applicants link to an application | PASS |
| previous applicants link to an application | PASS |
| POS applicants link to an application | PASS |
| installment applicants link to an application | PASS |
| credit-card applicants link to an application | PASS |
| bureau-balance contract IDs link to bureau | FAIL (3120184 offending rows) |
| application amounts are nonnegative | PASS |

## Missingness

Complete per-column counts, percentages, and inferred DuckDB types are stored in
`data_quality_details.json`; this report does not imply missing values are errors.

## Manifest

`data/manifests/home_credit_manifest.json`
