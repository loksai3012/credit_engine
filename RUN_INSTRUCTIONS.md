# AUREL run instructions

## Prerequisites

- Python 3.11+ (use a version with wheels available for NumPy/scikit-learn).
- Node.js 20+ and npm.
- Optional: Docker Compose.
- Optional for missing raw files: Kaggle CLI with authorized competition access.
- The full Home Credit CSV set is approximately 2.5 GB in this checkout.

## One-time setup and demo

```bash
bash scripts/setup.sh
```

This runs `make install` then fits small deterministic synthetic demo bundles.
The demo is not trained on Home Credit and UI/API labels identify it as
synthetic. Setup does not download source data.

## Required Make commands

| Command | Purpose / output | Input and execution |
|---|---|---|
| `make install` | Installs editable backend/test dependencies and locked frontend dependencies. | Requires network/package access; safe to rerun. |
| `make data` | Verifies source files and writes `data/manifests/home_credit_manifest.json`. | Uses local CSVs; attempts only missing Kaggle files if authorized. |
| `make validate-data` | Checks source schemas, applicant/contract keys, target values, and writes a data-quality report. | Scans large source files; requires installed DuckDB. |
| `make features` | Writes the two applicant-level Parquet datasets and feature dictionary/schema. | Requires all valid source tables and disk space for outputs. |
| `make train-application` | Trains Model B and writes `backend/artifacts/application_only/`. | Requires generated features; first run creates shared ID partitions. |
| `make train-full-history` | Trains Model A and writes `backend/artifacts/full_history/`. | Requires generated history features and the same split manifest. |
| `make train` | Runs feature generation and both model trainings sequentially. | Real-data operation; `make train FORCE=1` retrains without deleting existing bundles first. |
| `make test` | Runs backend pytest and frontend Vitest suites. | Requires `make install`; does not require the raw dataset. |
| `make api` | Runs FastAPI on `127.0.0.1:8000` in the foreground. | Use `AUREL_MODE=demo` with `make demo`, or `AUREL_MODE=real` with trained real bundles. |
| `make frontend` | Type-checks and builds both innovative and classic Vite modes. | Requires locked npm dependencies. |
| `make docker-up` | Builds and starts API plus both UI services. | Requires a running Docker daemon; demo mode is default. |

`make frontend-innovative` and `make frontend-classic` build each interface
separately. These build targets do not start development servers.
`make clean-interim` removes only regenerable `data/interim/`; it does not
remove raw data, processed features, or model bundles.

## Launch the two interfaces

```bash
bash scripts/run-innovative.sh
```

Starts the immersive version at `http://127.0.0.1:5173`.

```bash
bash scripts/run-classic.sh
```

Starts the professional version at `http://127.0.0.1:5174`. The scripts reuse
the same healthy API on port 8000 and start it in demo mode when needed. Run
both commands in separate terminals to use both simultaneously. Ctrl+C exits
the foreground frontend; because another interface may share the API, the API
is intentionally left running. Stop its printed PID with `kill <PID>` after
closing both UIs.

Port conflicts are reported and not forcibly killed. If Node/Python packages
are missing, use `bash scripts/setup.sh`. For WebGL failure, the Innovative
design falls back to readable decision history.

## Real-data workflow

The source files must be authorized and present at `data/raw/home_credit/`.
No raw data is included in project archives.

```bash
make data
make validate-data
make features
make train-application
make train-full-history
make train
```

`make data` skips acquisition when all eight tables exist and will not replace
files that conflict with an existing manifest. Configure Kaggle access using
the standard Kaggle CLI configuration outside this repository. Do not copy
credentials into `.env`, source control, or a ZIP. Review checksums and data
quality before using generated outputs. Real model training is not complete
unless both real bundles have actually been produced and reloaded successfully.

Set `AUREL_MODE=real` when running the API with those real bundles. Real mode
never substitutes synthetic models; readiness returns HTTP 503 when artifacts
are absent.

## API and tests

```bash
make demo
make api
```

In another terminal:

```bash
make test
make frontend
```

Example request (demo responses are synthetic):

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/score/application \
  -H 'Content-Type: application/json' \
  -d '{"AMT_INCOME_TOTAL":60000,"AMT_CREDIT":120000}'
```

## Docker

```bash
make docker-up
```

The API health check verifies model readiness, and both frontends wait for the
healthy API. Stop services with `docker compose down`; this keeps the named
decision-history volume. Do not use `docker compose down -v` to clean up
persistent decisions.

## Failure behavior

Make targets return nonzero on validation, training, test, build, or Docker
errors. Missing data, dependencies, Kaggle access, storage, or Docker are
blockers—not successful checks. See `reports/verification/` when a verification
run has been recorded.
