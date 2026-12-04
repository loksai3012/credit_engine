# Changes summary

- Added repository inspection record and an explicit remaining-work tracker.
- Added Makefile targets, backend dependency metadata, streaming source
  manifest logic, Kaggle CLI acquisition for missing tables, DuckDB data
  validation, and separate Parquet feature outputs.
- Added application/full-history feature contracts and feature dictionary
  generation.
- Added independent model training with a deterministic common applicant split,
  calibration partition, policy-validation partition, and locked test.
- Added expected-loss validation, FastAPI scoring/readiness/model/policy/
  explanation/history endpoints, and local SQLite decision storage.
- Added synthetic-only demo artifact generation.
- Added two distinct React/Vite design modes, the shared API client, applicant
  scoring and policy workflows, plus the Innovative Three.js visualization.
- Added launch/setup scripts, Docker files, CI, tests, run instructions, and
  delivery limitations.

Commands and results are recorded in the verification report once run; no
untested result is asserted here.
