import sqlite3

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from aurel import api


def test_application_contract_rejects_non_finite_numbers():
    with pytest.raises(ValidationError):
        api.ApplicationRequest.model_validate({"AMT_INCOME_TOTAL": float("inf"), "AMT_CREDIT": 500})


def test_demo_scoring_is_persisted_without_applicant_inputs(monkeypatch, tmp_path):
    database = tmp_path / "decisions.sqlite3"
    monkeypatch.setattr(api, "MODE", "demo")
    monkeypatch.setattr(api, "DATABASE", database)
    with TestClient(api.app) as client:
        readiness = client.get("/api/v1/health/ready")
        assert readiness.status_code == 200
        assert readiness.json()["synthetic_demo"] is True
        result = client.post(
            "/api/v1/score/application",
            json={"AMT_INCOME_TOTAL": 60000, "AMT_CREDIT": 120000},
        )
        assert result.status_code == 200, result.text
        body = result.json()
        assert body["synthetic_demo"] is True
        assert 0 <= body["target_event_probability"] <= 1
        assert body["expected_loss"] >= 0
        assert client.get("/api/v1/decisions").json()["decisions"][0]["decision_id"] == body["decision_id"]
    with sqlite3.connect(database) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(decisions)")}
        assert "applicant_features" not in columns
        assert connection.execute("SELECT count(*) FROM decisions").fetchone()[0] == 1


def test_full_history_contract_does_not_accept_an_empty_form(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MODE", "demo")
    monkeypatch.setattr(api, "DATABASE", tmp_path / "decisions.sqlite3")
    with TestClient(api.app) as client:
        response = client.post("/api/v1/score/full-history", json={"applicant_features": {}})
    assert response.status_code == 422
