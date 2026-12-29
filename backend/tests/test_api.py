"""Tests for root and health check API endpoints."""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    """Verify GET / returns expected system information and operational status."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "system": "PRE-SHIELD",
        "status": "running",
        "version": "0.1.0",
    }


def test_health_endpoint() -> None:
    """Verify GET /api/v1/health returns healthy service status."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "pre-shield-backend",
    }


def test_invalid_endpoint_not_found() -> None:
    """Verify requests to undefined routes return 404."""
    response = client.get("/api/v1/nonexistent")
    assert response.status_code == 404
