# AUREL task status

This tracker distinguishes implemented code from workflows actually run. The
Home Credit raw files are local inputs and are not included in the source ZIP.

## Completed and verified

- Inspected the original repository and documented the baseline in
  `REPOSITORY_INSPECTION.md`.
- Implemented source-file manifest/checksum tooling and generated
  `data/manifests/home_credit_manifest.json` from the eight already-present
  tables without downloading them.
- Implemented DuckDB schema, row-count, key, target, link, and missingness
  validation. The latest full run generated
  `reports/data_quality/DATA_QUALITY_REPORT.md`.
- Implemented applicant-level feature generation, distinct application-only
  and full-history contracts, and a feature dictionary. This code has not been
  run against the real dataset because the validation gate fails.
- Implemented independent Logistic Regression training workflows, deterministic
  applicant partitions, calibration, policy threshold selection, and metrics.
  Real models and real-data metrics have not been produced.
- Implemented illustrative expected-loss/policy logic, FastAPI scoring and
  readiness endpoints, and append-only SQLite demo decision history.
- Implemented two visually distinct frontend modes and their shared API
  workflows; the Innovative design includes a lazy-loaded Three.js view.
- Generated clearly labeled synthetic demo bundles; no Home Credit performance
  is claimed for them.
- Added Make targets, Docker Compose, CI scaffold, tests, launchers, and setup,
  run, and methodology documentation.
- `make test`: 19 backend tests and 2 frontend tests passed.
- `make lint`: Ruff passed.
- `make frontend`: both production builds passed.
- Docker stack health, UI/API requests, and applicant scoring were smoke-tested;
  the Compose services were stopped after verification.
- Both Bash launchers served their expected UI ports against a ready demo API.
  The smoke-test API and UI processes were stopped afterward.
- Dependency audit recorded zero npm vulnerabilities after upgrading Vitest.
- Created `AUREL_source_delivery.zip` and its SHA-256 sidecar. ZIP integrity and
  extraction checks passed; raw data, dependency/build directories, and
  credentials are excluded.

## Blocked or still needed

- **Data integrity gate:** `make validate-data` fails because 3,120,184
  `bureau_balance.csv` rows reference `SK_ID_BUREAU` values absent from
  `bureau.csv`. Investigate the source relationship and decide whether the
  contract is valid; do not suppress the failure without evidence.
- Run `make validate-data` successfully after resolving/documenting the source
  relationship. Until then, real feature generation and both real training
  workflows remain gated.
- Generate and inspect both real Parquet feature datasets, verify fresh-process
  model reload/parity, and report real held-out metrics only after successful
  real training.
- Add the unimplemented candidate comparisons/ablations, SHAP explanations,
  validated reason codes, fairness/drift/outcome monitoring, and expanded
  policy economics described in the specifications.
- Expand browser-level and end-to-end coverage and verify complete module
  parity across both designs.

See `reports/verification/MAKE_TARGET_VERIFICATION.md` and
`DELIVERY_REPORT.md` for command-level evidence and limitations.
