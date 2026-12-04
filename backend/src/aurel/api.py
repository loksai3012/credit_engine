from __future__ import annotations

import math
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from aurel.features.contracts import APPLICATION_ONLY_FEATURES, prepare_application
from aurel.risk import expected_loss, simulate_policy

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
MODE = os.getenv("AUREL_MODE", "demo").lower()
ARTIFACT_ROOT = ROOT / "backend" / "artifacts"
DATABASE = Path(os.getenv("AUREL_DATABASE_PATH", ROOT / "backend" / "aurel.sqlite3"))
LGD = float(os.getenv("AUREL_LGD", "0.45"))
if MODE not in {"demo", "real"}:
    raise ValueError("AUREL_MODE must be 'demo' or 'real'.")
if not math.isfinite(LGD) or not 0 <= LGD <= 1:
    raise ValueError("AUREL_LGD must be finite and between 0 and 1.")
MODELS: dict[str, dict[str, Any]] = {}


class ApplicationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    NAME_CONTRACT_TYPE: str | None = None
    CODE_GENDER: str | None = None
    FLAG_OWN_CAR: str | None = None
    FLAG_OWN_REALTY: str | None = None
    CNT_CHILDREN: float | None = None
    AMT_INCOME_TOTAL: float = Field(gt=0)
    AMT_CREDIT: float = Field(gt=0)
    AMT_ANNUITY: float | None = None
    AMT_GOODS_PRICE: float | None = None
    NAME_INCOME_TYPE: str | None = None
    NAME_EDUCATION_TYPE: str | None = None
    NAME_FAMILY_STATUS: str | None = None
    NAME_HOUSING_TYPE: str | None = None
    REGION_POPULATION_RELATIVE: float | None = None
    DAYS_BIRTH: float | None = None
    DAYS_EMPLOYED: float | None = None
    DAYS_REGISTRATION: float | None = None
    DAYS_ID_PUBLISH: float | None = None
    OWN_CAR_AGE: float | None = None
    EXT_SOURCE_1: float | None = None
    EXT_SOURCE_2: float | None = None
    EXT_SOURCE_3: float | None = None

    @field_validator("*", mode="before")
    @classmethod
    def reject_non_finite_numbers(cls, value: Any) -> Any:
        if isinstance(value, (int, float)) and not math.isfinite(float(value)):
            raise ValueError("Numeric inputs must be finite.")
        return value


class FullHistoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    applicant_features: dict[str, str | float | int | None]

    @model_validator(mode="after")
    def reject_non_finite_features(self):
        if any(
            isinstance(value, (int, float)) and not math.isfinite(float(value))
            for value in self.applicant_features.values()
        ):
            raise ValueError("Numeric applicant features must be finite.")
        return self


class PolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    probabilities: list[float]
    approval_threshold: float = Field(ge=0, le=1)
    rejection_threshold: float = Field(ge=0, le=1)


def load_models() -> None:
    MODELS.clear()
    folder = ARTIFACT_ROOT / ("demo" if MODE == "demo" else "")
    for model_name in ("application_only", "full_history"):
        artifact = folder / model_name / "bundle.joblib"
        if artifact.is_file():
            bundle = joblib.load(artifact)
            is_synthetic = bundle.get("metadata", {}).get("training_mode", "").startswith("synthetic")
            if is_synthetic and MODE != "demo":
                continue
            MODELS[model_name] = bundle


def init_database() -> None:
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS decisions (
              decision_id TEXT PRIMARY KEY,
              model_name TEXT NOT NULL,
              prediction REAL NOT NULL,
              lgd REAL NOT NULL,
              ead_proxy REAL NOT NULL,
              expected_loss REAL NOT NULL,
              recommendation TEXT NOT NULL,
              data_mode TEXT NOT NULL,
              created_at_utc TEXT NOT NULL
            )"""
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_models()
    init_database()
    yield


app = FastAPI(title="AUREL Credit Risk Intelligence API", version="0.1.0", lifespan=lifespan)


def score_features(model_name: str, features: pd.DataFrame, ead: float) -> dict[str, Any]:
    bundle = MODELS.get(model_name)
    if bundle is None:
        raise HTTPException(status_code=503, detail=f"{model_name} model artifact is not ready.")
    names = bundle["feature_names"]
    if list(features.columns) != names:
        raise HTTPException(status_code=422, detail="Feature names or order do not match model contract.")
    model = bundle["model"]
    logits = model.decision_function(features).reshape(-1, 1)
    probability = float(bundle["calibrator"].predict_proba(logits)[0, 1])
    loss = expected_loss(probability, LGD, float(ead))
    threshold = float(bundle["policy"]["risk_threshold"])
    recommendation = "review" if abs(probability - threshold) <= 0.05 else (
        "reject" if probability >= threshold else "approve"
    )
    decision_id = str(uuid.uuid4())
    created = datetime.now(UTC).isoformat()
    with sqlite3.connect(DATABASE) as connection:
        connection.execute(
            """INSERT INTO decisions
              (decision_id, model_name, prediction, lgd, ead_proxy, expected_loss,
               recommendation, data_mode, created_at_utc)
              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (decision_id, model_name, probability, LGD, float(ead), loss, recommendation, MODE, created),
        )
    return {
        "decision_id": decision_id,
        "model": bundle["metadata"],
        "target_event_probability": probability,
        "risk_threshold": threshold,
        "recommendation": recommendation,
        "expected_loss": loss,
        "financial_assumptions": {
            "lgd": LGD,
            "ead_proxy": float(ead),
            "formula": "TARGET-event probability x assumed LGD x requested AMT_CREDIT EAD proxy",
            "regulatory_measure": False,
        },
        "data_mode": MODE,
        "synthetic_demo": MODE == "demo",
        "missing_values_are_imputed_by_fitted_pipeline": bool(features.isna().any(axis=None)),
    }


@app.get("/api/v1/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@app.get("/api/v1/health/ready")
def ready() -> JSONResponse:
    ready_models = sorted(MODELS)
    required_models = {"application_only", "full_history"}
    is_ready = required_models.issubset(ready_models)
    return JSONResponse(
        status_code=200 if is_ready else 503,
        content={
            "status": "ready" if is_ready else "not_ready",
            "data_mode": MODE,
            "models": ready_models,
            "required_models": sorted(required_models),
            "synthetic_demo": MODE == "demo",
        },
    )


@app.get("/api/v1/models")
def models() -> dict[str, Any]:
    return {
        "data_mode": MODE,
        "models": [
            {"name": name, "metadata": bundle["metadata"], "metrics": bundle.get("metrics", {})}
            for name, bundle in MODELS.items()
        ],
    }


@app.post("/api/v1/score/application")
def score_application(request: ApplicationRequest) -> dict[str, Any]:
    frame = pd.DataFrame([request.model_dump()])
    frame = prepare_application(frame)
    features = frame.loc[:, APPLICATION_ONLY_FEATURES]
    return score_features("application_only", features, request.AMT_CREDIT)


@app.post("/api/v1/score/full-history")
def score_full_history(request: FullHistoryRequest) -> dict[str, Any]:
    bundle = MODELS.get("full_history")
    if bundle is None:
        raise HTTPException(status_code=503, detail="full_history model artifact is not ready.")
    required = bundle["feature_names"]
    supplied = request.applicant_features
    missing = [name for name in required if name not in supplied]
    extra = sorted(set(supplied) - set(required))
    if missing or extra:
        raise HTTPException(
            status_code=422,
            detail={"missing_features": missing, "unexpected_features": extra},
        )
    feature_frame = pd.DataFrame([{name: supplied[name] for name in required}])
    credit = supplied.get("AMT_CREDIT")
    if credit is None or float(credit) <= 0:
        raise HTTPException(status_code=422, detail="AMT_CREDIT must be provided as positive EAD proxy.")
    return score_features("full_history", feature_frame, float(credit))


@app.post("/api/v1/policy/simulate")
def policy(request: PolicyRequest) -> dict[str, Any]:
    try:
        return simulate_policy(
            request.probabilities,
            request.approval_threshold,
            request.rejection_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/explain/global")
def global_explanation(model_name: str = "application_only") -> dict[str, Any]:
    bundle = MODELS.get(model_name)
    if bundle is None:
        raise HTTPException(status_code=503, detail=f"{model_name} model artifact is not ready.")
    model = bundle["model"].named_steps["model"]
    transformed_names = bundle["model"].named_steps["preprocess"].get_feature_names_out()
    coefficients = np.abs(model.coef_[0])
    order = np.argsort(coefficients)[::-1][:20]
    return {
        "model": model_name,
        "method": "absolute logistic-regression coefficients",
        "warning": "Coefficient magnitude is not SHAP and does not establish causality.",
        "features": [
            {"feature": str(transformed_names[index]), "absolute_coefficient": float(coefficients[index])}
            for index in order
        ],
    }


@app.get("/api/v1/decisions")
def decisions(limit: int = 20) -> dict[str, Any]:
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 100.")
    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT decision_id, model_name, prediction, expected_loss, recommendation, data_mode, created_at_utc "
            "FROM decisions ORDER BY created_at_utc DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"decisions": [dict(row) for row in rows]}


@app.get("/api/v1/portfolio/summary")
def portfolio_summary() -> dict[str, Any]:
    return {
        "data_mode": MODE,
        "synthetic_demo": MODE == "demo",
        "message": "Portfolio outcome summaries require validated labelled evaluation data.",
        "metrics": {},
    }
