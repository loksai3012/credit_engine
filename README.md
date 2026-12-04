# AUREL | Explainable Credit Risk Intelligence & Financial Decisioning Engine

AUREL is an educational credit-risk decision-support prototype built around the
Home Credit Default Risk competition data. It separates application-only
scoring (Model B) from full-history feature scoring (Model A), computes an
assumption-based expected-loss proxy, persists an append-only decision ledger,
and offers two independent interface designs over one API.

> **Important:** Home Credit `TARGET` is described here as a payment-difficulty
> event label. Its observation horizon is not verified, so it is not called a
> 12-month PD. ECL is illustrative: event probability × assumed LGD × requested
> credit amount as an EAD proxy. This is not a lending approval service, IFRS 9,
> or CECL implementation.

## What exists

- Streaming CSV manifest/checksum tooling and DuckDB source checks.
- DuckDB-to-Parquet applicant features with a canonical application-only
  contract and historical aggregates.
- Independent Logistic Regression model bundles with separate calibration and
  policy-validation partitions, plus a shared applicant-ID split manifest.
- FastAPI scoring, readiness, model metadata, simple policy simulation, and
  append-only local SQLite decision history.
- Two distinct frontends over the same scoring API: a classic underwriting
  decision desk and an innovative risk-analytics cockpit, with shared scoring
  contracts but separate dashboard experiences.
- A clearly labelled deterministic synthetic demo, never a fallback in real
  mode.

See [RUN_INSTRUCTIONS.md](./RUN_INSTRUCTIONS.md),
[REPOSITORY_INSPECTION.md](./REPOSITORY_INSPECTION.md), and
[tasks.md](./tasks.md) for setup, evidence, and remaining work.

## Running the Two UI/UX Designs

Run `bash scripts/setup.sh` once. It installs dependencies and creates explicitly
synthetic demo models. The launcher starts or reuses the shared API.

### A. Innovative / Immersive UI

```bash
bash scripts/run-innovative.sh
```

Default URL: `http://127.0.0.1:5173`. The analytics cockpit includes an
interactive WebGL risk surface, saved-score distribution bands, and a
recommendation mix derived only from recent persisted decisions. It has an
accessible non-WebGL fallback.

### B. Classic / Professional UI

```bash
bash scripts/run-classic.sh
```

Default URL: `http://127.0.0.1:5174`. This is an operational underwriting
layout with an assessment call-to-action, recent decision register, and
decision-ledger summaries. Both designs call the same API on port 8000.

Both experiences show the configured model policy threshold and the
assumption-based expected-loss calculation after scoring. Dashboard summaries
are descriptive of at most the 20 most recent saved records; they are not
portfolio performance, realized losses, or a representative population.

### Run both simultaneously

Open two terminals in the project root and run one command in each. Either
launcher reuses an already healthy API. Ctrl+C stops the foreground Vite server;
the shared API remains available for the other design. Stop the printed API PID
with `kill <PID>` when both frontends are closed.

## Data and models

The eight competition tables are expected in `data/raw/home_credit/`. The
current checkout already contains them; `make data` verifies and manifests
these local files and does not download them again. If a table is missing, the
Kaggle CLI can acquire only that table when credentials and competition access
are configured. Never put Kaggle credentials in the repository.

The raw dataset is excluded from Git and ZIP delivery. The build pipeline
produces `data/processed/application_only_features.parquet` and
`data/processed/full_history_features.parquet`. Run `make train` only after
reviewing data-quality reports. The first implemented estimator is a
Logistic Regression baseline; LightGBM/XGBoost comparisons, SHAP, complete
fairness/drift work, and full UI test coverage remain outstanding.

## API

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`
- `GET /api/v1/models`
- `POST /api/v1/score/application`
- `POST /api/v1/score/full-history`
- `POST /api/v1/policy/simulate`
- `GET /api/v1/explain/global` (linear coefficients, not SHAP)
- `GET /api/v1/decisions`
- `GET /api/v1/portfolio/summary`

Run `make api` in demo mode after `make demo`. `AUREL_MODE=real` requires
separately trained real model bundles; a missing bundle produces not-ready /
HTTP 503 rather than silently loading demo data.

## Verification

Run `make test`, `make frontend`, and `make docker-up` for the relevant checks.
`make docker-up` starts the healthy compose stack in the background; use
`docker compose down` to stop it without deleting its decision-history volume.
Real-data validation and training scan multi-gigabyte inputs and require Python
dependencies, available disk, and significant runtime. Metrics are reported
only after actual training; synthetic demo scores are visibly labelled. See the
current delivery report for executed commands and blockers.

## Limitations

This implementation is an initial functional foundation, not the complete
multi-stage research and governance system in the detailed build specification.
It does not claim regulatory PD, profitability, causal explanations, SHAP,
production monitoring, legal fairness compliance, or full production
readiness. Review [tasks.md](./tasks.md) for the concrete remaining items.