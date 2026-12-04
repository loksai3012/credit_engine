# Methodology and limitations

## Data handling

Raw Kaggle CSVs remain local and are not redistributed. The source manifest
records file hashes, sizes, headers, row counts, and provenance. DuckDB performs
large-table aggregation; Parquet stores applicant-level results.

## Features

Model B uses a canonical application schema with an employment-sentinel flag
for `DAYS_EMPLOYED == 365243`, and income denominators are guarded against zero.
Model A adds grouped aggregates for bureau, bureau-balance delinquency
observations, previous applications, installments, POS accounts, and cards.
`MAX(DAYS_CREDIT)` is treated as the most recent bureau record; monthly rows are
not counted as distinct contracts.

## Split and calibration

A fixed-seed common applicant-ID partition is generated as 65% development,
10% calibration, 10% policy validation, and 15% locked test. Imputation and
encoding are fit on development only. Sigmoid calibration fits on the
calibration partition. A Youden-J threshold is selected on policy validation.
Test metrics are calculated after these choices. Model training artifacts
record the data fingerprint and split metadata.

## Risk interpretation

Output is probability of the dataset TARGET event, not verified-horizon PD.
Illustrative ECL is probability × assumed LGD × requested amount as EAD proxy.
The recommendation is a demonstration threshold, not an approved credit policy.

## Current gaps

Complete model comparison, confidence intervals, point-in-time audit for every
source, proper policy constraints, SHAP, fairness, and drift monitoring remain
future work. The interactive prototype must not be used as a lending system.
