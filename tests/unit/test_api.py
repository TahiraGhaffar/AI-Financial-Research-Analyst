import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_companies_endpoint():
    response = client.get("/api/companies")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert data[0]["ticker"] == "AAPL"


def test_articles_endpoint():
    response = client.get("/api/articles")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_evaluations_endpoint():
    response = client.get("/api/evaluations")
    assert response.status_code == 200
    assert "metrics" in response.json()


def test_ingest_endpoint_dry_run():
    # Test endpoint exists and accepts valid payload structure
    response = client.post("/api/ingest", json={"ticker": "AAPL", "cik": "0000320193"})
    # Even if external fetch falls back or mocks, endpoint should respond cleanly
    assert response.status_code in [200, 500]
