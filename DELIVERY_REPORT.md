# AUREL delivery report

## Delivery state

AUREL is a functional but partial source implementation of the requested
credit-risk decision-support prototype. It is not a complete credit-risk
product, a production lending system, or a 90+ score delivery. The original
repository contained a README and local competition data; the implementation
and known limitations are recorded in `REPOSITORY_INSPECTION.md` and
`tasks.md`.

## Implemented

- Source manifest, checksums, missing-file acquisition path, DuckDB validation,
  and feature-generation code.
- Separate application-only and full-history feature contracts and independent
  Logistic Regression training workflows.
- FastAPI scoring/readiness/model/policy/explanation/history endpoints, an
  illustrative expected-loss calculation, and SQLite decision history.
- Two distinct frontend modes sharing API workflows, including a lazy-loaded
  visualization in the Innovative mode.
- Clearly labeled synthetic demo bundles, Make targets, Docker Compose, CI
  scaffold, tests, launchers, and setup/run documentation.

## Verification results

- `make test`: passed (19 backend tests, 2 frontend tests).
- `make lint`: passed (Ruff).
- `make frontend`: passed (Innovative and Classic production builds).
- `make data`: passed; all eight local source files were manifested without
  downloading data.
- `make validate-data`: **failed as intended on an unresolved source integrity
  check**; 3,120,184 bureau-balance rows reference bureau IDs absent from
  `bureau.csv`. See `reports/data_quality/DATA_QUALITY_REPORT.md`.
- Both UI launchers, Docker service readiness, and demo applicant scoring were
  smoke-tested. Test services were stopped after checks.
- npm audit reported zero vulnerabilities after the Vitest update.

Full command results are recorded in
`reports/verification/MAKE_TARGET_VERIFICATION.md`.

## Real data, models, and metrics

Real feature generation and real model training are not complete because the
source validation gate fails. No real model bundles, model-performance
metrics, or claims of Home Credit predictive performance are included. The
bundles used for demo verification are synthetic only. The Home Credit target
observation horizon remains unverified. LGD 45% and requested credit as EAD
are illustrative assumptions; the resulting expected loss is not a regulatory
measure.

The raw Home Credit files are excluded from Git and the delivery ZIP. The ZIP
contains source, documentation, reports, manifests, and small synthetic demo
artifacts; it excludes raw data, credentials, dependency directories, caches,
and bulky generated intermediates.

The validated archive is `AUREL_source_delivery.zip`; its SHA-256 is recorded
in `AUREL_source_delivery.SHA256SUMS.txt`.

## Known gaps

- The bureau-balance-to-bureau relationship must be resolved or supported by
  source evidence before real processing is unblocked.
- Candidate comparison is limited to Logistic Regression; boosting/XGBoost
  comparisons and ablations are not implemented.
- Advanced confidence intervals and complete calibration reporting are not
  implemented.
- Coefficient inspection is not SHAP; validated reason codes, complete
  fairness analysis, PSI/KS drift, and mature-outcome monitoring are
  outstanding.
- Policy simulation lacks complete exposure-weighted economics and outcome
  metrics.
- Frontend tests are focused; browser end-to-end tests, screenshots, and full
  workflow parity remain outstanding.
- Outcome linkage, applicant pseudonymization, and full audit/governance
  schemas remain outstanding.
