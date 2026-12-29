"""Tests 33-44: Decision API, AST Architectural Isolation, and Model Integrity.

Covers:
33. Observation model unchanged
34. No sqlalchemy imports in engine/decision
35. No psycopg imports in engine/decision
36. No psycopg2 imports in engine/decision
37. No simulator imports in engine/decision
38. No fastapi/httpx/requests imports inside engine/decision
39. extra="forbid" enforced on RAIAssessment and AWEAssessment
40. Assessment models immutable (frozen)
41. API returns HTTP 200 on valid request
42. Invalid request returns HTTP 422
43. Response contains rai and awe matching schemas
44. API performs zero database writes
"""

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.app.models.baseline_profile_db import BaselineProfileDB
from backend.app.models.observation import Observation, ParameterType
from backend.app.models.observation_db import ObservationDB
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


def make_test_payload(site_id: str = "SITE_DECISION_TEST", state: str = "S2") -> dict:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    evidence = {
        "site_id": site_id,
        "timestamp": t0,
        "rainfall_feature": {
            "site_id": site_id,
            "parameter": "rainfall",
            "window_start": t0,
            "window_end": t0,
            "sample_count": 5,
            "latest_value": 10.0,
            "first_value": 10.0,
            "mean": 10.0,
            "minimum": 10.0,
            "maximum": 10.0,
            "absolute_change": 0.0,
            "rate_of_change": 0.0,
            "trend_direction": "RISING",
            "anomaly_count": 1,
            "anomaly_ratio": 0.2,
        },
        "water_level_feature": {
            "site_id": site_id,
            "parameter": "water_level",
            "window_start": t0,
            "window_end": t0,
            "sample_count": 5,
            "latest_value": 1.5,
            "first_value": 1.5,
            "mean": 1.5,
            "minimum": 1.5,
            "maximum": 1.5,
            "absolute_change": 0.0,
            "rate_of_change": 0.0,
            "trend_direction": "RISING",
            "anomaly_count": 1,
            "anomaly_ratio": 0.2,
        },
        "soil_moisture_feature": {
            "site_id": site_id,
            "parameter": "soil_moisture",
            "window_start": t0,
            "window_end": t0,
            "sample_count": 5,
            "latest_value": 25.0,
            "first_value": 25.0,
            "mean": 25.0,
            "minimum": 25.0,
            "maximum": 25.0,
            "absolute_change": 0.0,
            "rate_of_change": 0.0,
            "trend_direction": "STABLE",
            "anomaly_count": 0,
            "anomaly_ratio": 0.0,
        },
        "available_parameters": ["rainfall", "water_level", "soil_moisture"],
        "missing_parameters": [],
        "coverage_ratio": 1.0,
        "anomaly_count": 2,
        "anomalous_parameters": ["rainfall", "water_level"],
    }
    state_assessment = {
        "site_id": site_id,
        "timestamp": t0,
        "state": state,
        "previous_state": "S1",
        "state_changed": True,
        "evidence_coverage": 1.0,
        "anomaly_count": 2,
        "anomalous_parameters": ["rainfall", "water_level"],
        "supporting_reasons": ["Multiple supporting indicators: 2 channels rising"],
    }
    return {
        "state_assessment": state_assessment,
        "evidence": evidence,
    }


# 33. Observation model unchanged
def test_33_observation_model_unchanged():
    fields = Observation.model_fields.keys()
    assert "observation_id" in fields
    assert "timestamp" in fields
    assert "received_at" in fields
    assert "site_id" in fields
    assert "source_id" in fields
    assert "sensor_id" in fields
    assert "parameter" in fields
    assert "value" in fields
    assert "unit" in fields
    # Analytical fields MUST NOT exist in Observation
    assert "rai_score" not in fields
    assert "awe_minutes" not in fields
    assert "estimated_window" not in fields
    assert "hazard_state" not in fields
    assert "alert_level" not in fields


# 34-38. AST checks on engine/decision/*.py
def _check_decision_ast(forbidden: set[str]):
    decision_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "decision"
    assert decision_dir.is_dir(), f"Directory {decision_dir} does not exist"
    py_files = list(decision_dir.glob("*.py"))
    assert len(py_files) > 0, "No python files found in engine/decision"

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, f"Forbidden from-import '{node.module}' in {py_file.name}"


def test_34_no_sqlalchemy_imports():
    _check_decision_ast({"sqlalchemy"})


def test_35_no_psycopg_imports():
    _check_decision_ast({"psycopg"})


def test_36_no_psycopg2_imports():
    _check_decision_ast({"psycopg2"})


def test_37_no_simulator_imports():
    _check_decision_ast({"simulator"})


def test_38_no_fastapi_httpx_requests_imports():
    _check_decision_ast({"fastapi", "httpx", "requests"})


# 39. extra="forbid" enforced on RAIAssessment and AWEAssessment
def test_39_extra_forbid_enforced():
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        RAIAssessment(
            site_id="SITE_TEST",
            state=StateLevel.S1,
            evidence_coverage=1.0,
            anomaly_ratio=0.0,
            rising_parameter_count=0,
            anomalous_parameter_count=0,
            rai_score=0.5,
            confidence=1.0,
            extra_forbidden_field="invalid",
        )

    with pytest.raises(ValidationError):
        AWEAssessment(
            site_id="SITE_TEST",
            state=StateLevel.S1,
            rai_score=0.5,
            confidence=1.0,
            status=AWEStatus.ESTIMATED,
            extra_forbidden_field="invalid",
        )


# 40. Assessment models immutable (frozen)
def test_40_assessment_models_immutable():
    rai = RAIAssessment(
        site_id="SITE_TEST",
        state=StateLevel.S1,
        evidence_coverage=1.0,
        anomaly_ratio=0.0,
        rising_parameter_count=0,
        anomalous_parameter_count=0,
        rai_score=0.5,
        confidence=1.0,
    )
    with pytest.raises(ValidationError):
        rai.rai_score = 0.9

    awe = AWEAssessment(
        site_id="SITE_TEST",
        state=StateLevel.S1,
        rai_score=0.5,
        confidence=1.0,
        status=AWEStatus.ESTIMATED,
    )
    with pytest.raises(ValidationError):
        awe.estimated_window_minutes = 30.0


# 41. API returns HTTP 200 on valid request
def test_41_api_returns_200(client: TestClient):
    payload = make_test_payload(site_id="SITE_API_200", state="S2")
    response = client.post("/api/v1/decision/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "rai" in data
    assert "awe" in data
    assert data["rai"]["site_id"] == "SITE_API_200"
    assert data["rai"]["state"] == "S2"
    assert data["awe"]["status"] == "ESTIMATED"
    assert data["awe"]["estimated_window_minutes"] is not None


# 42. Invalid request returns HTTP 422
def test_42_invalid_request_returns_422(client: TestClient):
    # Missing evidence field
    payload = {"state_assessment": {}}
    response = client.post("/api/v1/decision/evaluate", json=payload)
    assert response.status_code == 422

    # Forbidden extra field in request
    valid_payload = make_test_payload()
    valid_payload["unauthorized_field"] = "malicious"
    response2 = client.post("/api/v1/decision/evaluate", json=valid_payload)
    assert response2.status_code == 422


# 43. Response contains rai and awe matching schemas
def test_43_response_matches_schemas(client: TestClient):
    payload = make_test_payload(site_id="SITE_SCHEMA_CHECK", state="S3")
    response = client.post("/api/v1/decision/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Validate Pydantic deserialization
    rai = RAIAssessment.model_validate(data["rai"])
    awe = AWEAssessment.model_validate(data["awe"])

    assert rai.site_id == "SITE_SCHEMA_CHECK"
    assert rai.state == StateLevel.S3
    assert 0.0 <= rai.rai_score <= 1.0
    assert 0.0 <= rai.confidence <= 1.0
    assert len(rai.reasons) > 0

    assert awe.site_id == "SITE_SCHEMA_CHECK"
    assert awe.state == StateLevel.S3
    assert awe.status == AWEStatus.ESTIMATED
    assert awe.estimated_window_minutes is not None
    assert 1.0 <= awe.estimated_window_minutes <= 60.0
    assert len(awe.reasons) > 0


# 44. API performs zero database writes
def test_44_api_performs_zero_database_writes(client: TestClient, db_session: Session):
    obs_before = db_session.query(ObservationDB).count()
    base_before = db_session.query(BaselineProfileDB).count()

    payload = make_test_payload(site_id="SITE_NO_DB_WRITE", state="S1")
    response = client.post("/api/v1/decision/evaluate", json=payload)
    assert response.status_code == 200

    obs_after = db_session.query(ObservationDB).count()
    base_after = db_session.query(BaselineProfileDB).count()

    assert obs_after == obs_before
    assert base_after == base_before
