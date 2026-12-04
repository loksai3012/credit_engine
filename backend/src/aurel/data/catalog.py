from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
RAW = ROOT / "data" / "raw" / "home_credit"
MANIFEST = ROOT / "data" / "manifests" / "home_credit_manifest.json"
SOURCE_URL = "https://www.kaggle.com/competitions/home-credit-default-risk/data"
FILES: dict[str, tuple[str, ...]] = {
    "application_train.csv": ("SK_ID_CURR", "TARGET", "AMT_INCOME_TOTAL", "AMT_CREDIT"),
    "application_test.csv": ("SK_ID_CURR", "AMT_INCOME_TOTAL", "AMT_CREDIT"),
    "bureau.csv": ("SK_ID_CURR", "SK_ID_BUREAU", "DAYS_CREDIT"),
    "bureau_balance.csv": ("SK_ID_BUREAU", "MONTHS_BALANCE", "STATUS"),
    "previous_application.csv": ("SK_ID_PREV", "SK_ID_CURR", "NAME_CONTRACT_STATUS"),
    "POS_CASH_balance.csv": ("SK_ID_PREV", "SK_ID_CURR", "MONTHS_BALANCE"),
    "installments_payments.csv": ("SK_ID_PREV", "SK_ID_CURR", "DAYS_INSTALMENT"),
    "credit_card_balance.csv": ("SK_ID_PREV", "SK_ID_CURR", "MONTHS_BALANCE"),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def csv_metadata(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        columns = next(reader, None)
        if not columns:
            raise ValueError(f"{path.name} is empty or has no CSV header")
        rows = sum(1 for _ in reader)
    return {"columns": columns, "row_count": rows}


def build_manifest() -> dict[str, Any]:
    missing = [name for name in FILES if not (RAW / name).is_file()]
    if missing:
        raise FileNotFoundError(
            "Required Home Credit source files are missing: "
            + ", ".join(missing)
            + ". Use the Kaggle download instructions; no synthetic replacement is used."
        )

    previous: dict[str, Any] = {}
    if MANIFEST.exists():
        try:
            previous = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Existing manifest is invalid: {MANIFEST}") from exc
    old_files = previous.get("files", {})
    records: dict[str, Any] = {}
    for name, required in FILES.items():
        path = RAW / name
        meta = csv_metadata(path)
        absent = [column for column in required if column not in meta["columns"]]
        if absent:
            raise ValueError(f"{name} is missing required columns: {', '.join(absent)}")
        checksum = sha256_file(path)
        old = old_files.get(name)
        if old and old.get("sha256") != checksum:
            raise ValueError(
                f"Checksum mismatch for {name}; the existing source file differs from the "
                "recorded manifest. It was not overwritten. Review the file before updating "
                "the manifest."
            )
        records[name] = {
            "size_bytes": path.stat().st_size,
            "sha256": checksum,
            "row_count": meta["row_count"],
            "columns": meta["columns"],
            "validated_required_columns": list(required),
            "column_types": "CSV fields are read as strings; types are inferred by DuckDB during processing.",
        }
    return {
        "dataset_name": "Home Credit Default Risk",
        "source_url": SOURCE_URL,
        "acquisition_method": "pre-existing local Kaggle competition CSVs; no download performed",
        "download_timestamp": None,
        "dataset_revision": previous.get("dataset_revision"),
        "created_at_utc": datetime.now(UTC).isoformat(),
        "source_provenance": "Local source files already present at initial repository inspection.",
        "validation_status": "required file headers, row counts, file sizes, and SHA-256 recorded",
        "files": records,
    }


def verify_manifest(manifest: dict[str, Any]) -> None:
    for name in FILES:
        path = RAW / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing required file: {path}")
        expected = manifest.get("files", {}).get(name)
        if not expected:
            raise ValueError(f"Manifest entry is missing for {name}")
        actual = sha256_file(path)
        if actual != expected.get("sha256"):
            raise ValueError(f"Checksum mismatch for {name}; source data is not verified.")
        if path.stat().st_size != expected.get("size_bytes"):
            raise ValueError(f"File size mismatch for {name}.")


def main() -> int:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    manifest = build_manifest()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Verified existing local CSVs; no download performed. Manifest: {MANIFEST}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, csv.Error) as exc:
        print(f"data: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
