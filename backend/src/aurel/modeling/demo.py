from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from aurel.features.contracts import (
    APPLICATION_ONLY_FEATURES,
    CATEGORICAL_FEATURES,
    FULL_HISTORY_FEATURES,
)
from aurel.modeling.train import build_pipeline

ROOT = Path(__file__).resolve().parents[4]
ARTIFACT_ROOT = ROOT / "backend" / "artifacts"


def sample_frame(features: tuple[str, ...], rows: int = 480) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(2026)
    frame = pd.DataFrame(index=np.arange(rows))
    for name in features:
        if name in CATEGORICAL_FEATURES:
            frame[name] = rng.choice(["demo_a", "demo_b", "demo_c"], size=rows)
        elif name == "days_employed_sentinel":
            frame[name] = rng.integers(0, 2, size=rows)
        else:
            frame[name] = rng.normal(0, 1, size=rows)
    score = frame.select_dtypes(include="number").fillna(0).sum(axis=1).to_numpy()
    probabilities = 1 / (1 + np.exp(-score / 5))
    labels = rng.binomial(1, probabilities)
    return frame, labels


def main() -> None:
    for name, features in (
        ("application_only", APPLICATION_ONLY_FEATURES),
        ("full_history", FULL_HISTORY_FEATURES),
    ):
        X, y = sample_frame(features)
        model = build_pipeline(features)
        model.fit(X, y)
        logits = model.decision_function(X).reshape(-1, 1)
        calibrator = LogisticRegression(solver="lbfgs", random_state=41).fit(logits, y)
        output = ARTIFACT_ROOT / "demo" / name
        output.mkdir(parents=True, exist_ok=True)
        bundle = {
            "model": model,
            "calibrator": calibrator,
            "feature_names": list(features),
            "categorical_features": [feature for feature in CATEGORICAL_FEATURES if feature in features],
            "policy": {"risk_threshold": 0.5, "method": "synthetic demonstration threshold"},
            "metrics": {},
            "metadata": {
                "model_name": name,
                "model_version": "demo-0.1.0",
                "training_mode": "synthetic demo only; never Home Credit performance",
                "target": "synthetic demonstration label",
                "feature_count": len(features),
                "trained_at_utc": datetime.now(UTC).isoformat(),
            },
        }
        joblib.dump(bundle, output / "bundle.joblib")
        (output / "manifest.json").write_text(
            json.dumps(bundle["metadata"], indent=2) + "\n", encoding="utf-8"
        )
    print(f"Synthetic demonstration bundles saved under {ARTIFACT_ROOT / 'demo'}")


if __name__ == "__main__":
    main()
