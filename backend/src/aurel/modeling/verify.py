from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("application_only", "full_history"), required=True)
    parser.add_argument("--expected", type=float)
    args = parser.parse_args()
    path = ROOT / "backend" / "artifacts" / args.model / "bundle.joblib"
    bundle = joblib.load(path)
    row = json.loads(sys.stdin.read())[0] if not sys.stdin.isatty() else None
    if row is not None:
        features = bundle["feature_names"]
        if list(row) != features:
            row = {name: row.get(name) for name in features}
        frame = pd.DataFrame([{name: row[name] for name in features}])
        logits = bundle["model"].decision_function(frame).reshape(-1, 1)
        probability = float(bundle["calibrator"].predict_proba(logits)[0, 1])
        if not 0 <= probability <= 1:
            raise ValueError("Reloaded model emitted a probability outside [0, 1].")
        if args.expected is None or abs(probability - args.expected) > 1e-10:
            raise ValueError(
                f"Fresh-process prediction parity failed: expected {args.expected}, received {probability}."
            )
        print(f"Fresh-process {args.model} parity passed: {probability:.12f}")
    else:
        if not bundle.get("feature_names") or not bundle.get("model") or not bundle.get("calibrator"):
            raise ValueError(f"{args.model} bundle is incomplete.")
        print(f"Loaded {args.model} artifact in a fresh process.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
