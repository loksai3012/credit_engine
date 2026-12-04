# Repository inspection

## Baseline

Inspection performed before adding project code. The repository initially contained:

```text
.
├── .gitignore
├── README.md
└── data/
    └── raw/home_credit/
        ├── HomeCredit_columns_description.csv
        ├── POS_CASH_balance.csv
        ├── application_test.csv
        ├── application_train.csv
        ├── bureau.csv
        ├── bureau_balance.csv
        ├── credit_card_balance.csv
        ├── installments_payments.csv
        ├── previous_application.csv
        └── sample_submission.csv
```

The eight required source tables are present. Their headers were read directly
from the files; `application_train.csv` has 122 columns including `TARGET`,
`application_test.csv` has 121, and the six history tables have their expected
applicant/contract identifiers. The source directory occupies approximately
2.5 GB.

## Existing implementation inventory

- **Makefile / targets:** no Makefile or targets existed.
- **Ingestion and feature scripts:** none existed.
- **Training scripts or model artifacts:** none existed.
- **Backend and tests:** none existed.
- **Frontend and frontend tests:** none existed.
- **Data manifest:** none existed.
- **Dependencies/configuration:** no Python or frontend dependency manifest
  existed.
- **Documentation:** `README.md` contained only the repository title.
- **Git ignore:** `.gitignore` already excludes credentials and all CSVs, as
  well as `data/raw/`, `data/interim/`, and `data/processed/`. These protections
  are retained so competition data is not added to source archives.

## Reuse and planned work

The existing CSV files are reused as read-only source inputs; no acquisition is
needed. `.gitignore` is retained. There were no existing scripts or model
artifacts to repair or duplicate. Missing components to add include data
manifest/validation, feature generation, independent training entry points,
the API, frontend modes and launchers, tests, and operational documentation.

The implementation must treat the Home Credit target as a payment-difficulty
event proxy, not a verified 12-month PD. Real training and generated dataset
outputs will only be claimed when their commands actually run successfully.
