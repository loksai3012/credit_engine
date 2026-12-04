# Verification record

## Executed commands

| Command/check | Result | Evidence |
|---|---|---|
| `make data` | PASS | All eight existing local CSVs verified; manifest generated; no download performed. |
| `make validate-data` | BLOCKED | All schema, count, key, target, and application-link checks passed except bureau-balance contract IDs: 3,120,184 offending rows. |
| `make test` | PASS | 19 backend tests and 2 frontend tests passed. One Starlette/httpx deprecation warning was emitted. |
| `make lint` | PASS | Ruff reported all checks passed. |
| `make frontend` | PASS | Innovative and Classic production builds and TypeScript checks passed. |
| `make docker-up` | PASS | API became healthy; both frontends served HTTP 200; API scoring smoke test succeeded. Services were stopped after testing. |
| `bash scripts/run-innovative.sh` | PASS | Served port 5173; shared API reported demo readiness. Process stopped after smoke test. |
| `bash scripts/run-classic.sh` | PASS | Served port 5174; shared API reported demo readiness. Process stopped after smoke test. |
| npm audit | PASS | Zero vulnerabilities reported after upgrading Vitest to 5.1.2. |

## Gate and commands not run

`make features`, `make train-application`, `make train-full-history`, and
`make train` were not run because their validation prerequisite fails. No real
feature outputs or real model metrics are claimed.

The data-quality report is at `reports/data_quality/DATA_QUALITY_REPORT.md`.
The generated manifest records local source file metadata; raw source data is
not part of this package.

## Delivery archive

`AUREL_source_delivery.zip` passed `unzip -tq`, temporary extraction, required
file checks, and excluded-content checks. It contains source, documentation,
manifests, reports, and explicitly synthetic demo artifacts; it excludes raw
data, credentials, dependency directories, caches, and generated bulky
intermediates.

The SHA-256 sidecar is `AUREL_source_delivery.SHA256SUMS.txt`; the checksum was
verified with `sha256sum --check`.
