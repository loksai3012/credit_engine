from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from aurel.features.contracts import (
    APPLICATION_ONLY_FEATURES,
    CATEGORICAL_FEATURES,
    FULL_HISTORY_FEATURES,
)

ROOT = Path(__file__).resolve().parents[4]
FEATURE_DIR = ROOT / "data" / "processed"
ARTIFACT_ROOT = ROOT / "backend" / "artifacts"
SPLITS = ARTIFACT_ROOT / "splits" / "applicant_id_splits.json"
SEED = 41


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def label_fingerprint(frame: pd.DataFrame) -> str:
    ordered = frame.sort_values("SK_ID_CURR")[["SK_ID_CURR", "TARGET"]]
    return hashlib.sha256(
        ordered.to_csv(index=False, lineterminator="\n").encode("utf-8")
    ).hexdigest()


def create_splits(path: Path, frame: pd.DataFrame) -> dict[str, list[int]]:
    ids = frame["SK_ID_CURR"].astype("int64").to_numpy()
    labels = frame["TARGET"].astype("int8").to_numpy()
    dev, remaining, _, y_remaining = train_test_split(
        ids, labels, test_size=0.35, random_state=SEED, stratify=labels
    )
    calibration, remaining, _, y_remaining = train_test_split(
        remaining, y_remaining, test_size=5 / 7, random_state=SEED, stratify=y_remaining
    )
    policy, test, _, _ = train_test_split(
        remaining, y_remaining, test_size=0.6, random_state=SEED, stratify=y_remaining
    )
    result = {
        "development": sorted(map(int, dev)),
        "calibration": sorted(map(int, calibration)),
        "policy_validation": sorted(map(int, policy)),
        "locked_test": sorted(map(int, test)),
    }
    all_ids = [identifier for partition in result.values() for identifier in partition]
    if len(all_ids) != len(set(all_ids)) or len(all_ids) != len(ids):
        raise ValueError("Applicant-ID partitions overlap or omit eligible applicants.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "seed": SEED,
                "proportions": {"development": 0.65, "calibration": 0.10, "policy_validation": 0.10, "locked_test": 0.15},
                "target": "TARGET event; observation horizon not verified",
                "target_assignment_sha256": label_fingerprint(frame),
                "partitions": result,
            },
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf-8",
    )
    return result


def get_splits(frame: pd.DataFrame) -> dict[str, list[int]]:
    if SPLITS.exists():
        existing = json.loads(SPLITS.read_text(encoding="utf-8"))
        fingerprint = existing.get("target_assignment_sha256")
        if fingerprint == label_fingerprint(frame):
            partitions = existing["partitions"]
            used = {value for values in partitions.values() for value in values}
            if len(used) == len(frame) and used == set(frame["SK_ID_CURR"].astype(int)):
                return partitions
        raise ValueError("Existing split manifest is stale; preserve it and review before regenerating.")
    return create_splits(SPLITS, frame)


def build_pipeline(features: tuple[str, ...]) -> Pipeline:
    categorical = [name for name in CATEGORICAL_FEATURES if name in features]
    numerical = [name for name in features if name not in categorical]
    preprocess = ColumnTransformer(
        [
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numerical),
            ("categorical", Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encode", OneHotEncoder(handle_unknown="ignore")),
            ]), categorical),
        ],
        remainder="drop",
    )
    return Pipeline([
        ("preprocess", preprocess),
        ("model", LogisticRegression(max_iter=250, class_weight="balanced", solver="liblinear", random_state=SEED)),
    ])


def calibrated_probability(model: Pipeline, calibrator: LogisticRegression, features: pd.DataFrame) -> np.ndarray:
    logits = model.decision_function(features).reshape(-1, 1)
    return calibrator.predict_proba(logits)[:, 1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("application_only", "full_history"), required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    model_name = args.model
    filename = f"{model_name}_features.parquet"
    path = FEATURE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing features: run `make features` first ({path}).")
    features = APPLICATION_ONLY_FEATURES if model_name == "application_only" else FULL_HISTORY_FEATURES
    fields = ["SK_ID_CURR", "TARGET", *features]
    selected = ", ".join(f'"{name}"' for name in fields)
    with duckdb.connect() as connection:
        data = connection.execute(
            f"SELECT {selected} FROM read_parquet(?)", [str(path)]
        ).df()
    artifact_dir = ARTIFACT_ROOT / model_name
    artifact_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = artifact_dir / "bundle.joblib"
    fingerprint = digest_file(path)
    if bundle_path.exists() and not args.force:
        bundle = joblib.load(bundle_path)
        if bundle.get("metadata", {}).get("feature_data_sha256") == fingerprint:
            print(f"Reusing validated {model_name} artifact; use --force to retrain.")
            return 0
        raise ValueError(f"Existing {bundle_path} is stale; pass --force to retrain.")

    with duckdb.connect() as connection:
        app_frame = connection.execute(
            'SELECT "SK_ID_CURR", "TARGET" FROM read_parquet(?)',
            [str(FEATURE_DIR / "application_only_features.parquet")],
        ).df()
    splits = get_splits(app_frame)
    split_lookup = {
        name: set(ids) for name, ids in splits.items()
    }
    applicant_ids = data["SK_ID_CURR"].astype(int)
    partition_masks = {
        name: applicant_ids.isin(ids) for name, ids in split_lookup.items()
    }
    if sum(int(mask.sum()) for mask in partition_masks.values()) != len(data):
        raise ValueError(f"{model_name} applicant IDs do not match common split manifest.")
    X = data.loc[:, features]
    y = data["TARGET"].astype("int8")

    start = time.perf_counter()
    model = build_pipeline(features)
    model.fit(X.loc[partition_masks["development"]], y.loc[partition_masks["development"]])
    calibration_logits = model.decision_function(X.loc[partition_masks["calibration"]]).reshape(-1, 1)
    calibrator = LogisticRegression(solver="lbfgs", random_state=SEED)
    calibrator.fit(calibration_logits, y.loc[partition_masks["calibration"]])
    policy_scores = calibrated_probability(model, calibrator, X.loc[partition_masks["policy_validation"]])
    policy_labels = y.loc[partition_masks["policy_validation"]].to_numpy()
    candidates = np.unique(np.quantile(policy_scores, np.linspace(0.05, 0.95, 91)))
    threshold = max(
        candidates,
        key=lambda value: (
            np.mean((policy_scores >= value) & (policy_labels == 1))
            - np.mean((policy_scores >= value) & (policy_labels == 0))
        ),
    )
    test_mask = partition_masks["locked_test"]
    test_scores = calibrated_probability(model, calibrator, X.loc[test_mask])
    test_labels = y.loc[test_mask].to_numpy()
    predictions = test_scores >= threshold
    metrics = {
        "roc_auc": float(roc_auc_score(test_labels, test_scores)),
        "average_precision": float(average_precision_score(test_labels, test_scores)),
        "brier_score": float(brier_score_loss(test_labels, test_scores)),
        "log_loss": float(log_loss(test_labels, test_scores)),
        "threshold_selected_on_policy_validation": float(threshold),
        "test_count": len(test_labels),
        "test_positive_rate": float(test_labels.mean()),
        "test_accuracy_at_policy_threshold": float(np.mean(predictions == test_labels)),
        "training_seconds": float(time.perf_counter() - start),
    }
    bundle = {
        "model": model,
        "calibrator": calibrator,
        "feature_names": list(features),
        "categorical_features": [name for name in CATEGORICAL_FEATURES if name in features],
        "policy": {
            "risk_threshold": float(threshold),
            "method": "Youden J on calibrated policy-validation predictions; not a lending approval policy",
            "lgd_assumption": 0.45,
            "ead_assumption": "requested AMT_CREDIT proxy",
        },
        "metrics": metrics,
        "metadata": {
            "model_name": model_name,
            "model_version": "0.1.0",
            "training_mode": "real Home Credit",
            "target": "Home Credit TARGET payment-difficulty event; horizon not verified",
            "feature_data_sha256": fingerprint,
            "split_manifest": str(SPLITS.relative_to(ROOT)),
            "seed": SEED,
            "trained_at_utc": datetime.now(UTC).isoformat(),
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "feature_count": len(features),
        },
    }
    joblib.dump(bundle, bundle_path)
    (artifact_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    (artifact_dir / "feature_schema.json").write_text(
        json.dumps({"feature_names": list(features)}, indent=2) + "\n", encoding="utf-8"
    )
    parity_features = X.loc[test_mask].iloc[[0]]
    expected = float(calibrated_probability(model, calibrator, parity_features)[0])
    subprocess.run(
        [
            sys.executable,
            "-m",
            "aurel.modeling.verify",
            "--model",
            model_name,
            "--expected",
            repr(expected),
        ],
        input=parity_features.to_json(orient="records"),
        text=True,
        check=True,
    )
    artifact_manifest = {
        "bundle_sha256": digest_file(bundle_path),
        "feature_schema_sha256": digest_file(artifact_dir / "feature_schema.json"),
        "metrics_sha256": digest_file(artifact_dir / "metrics.json"),
        "training_data_sha256": fingerprint,
    }
    (artifact_dir / "manifest.json").write_text(
        json.dumps(artifact_manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Trained {model_name}: {bundle_path}")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
