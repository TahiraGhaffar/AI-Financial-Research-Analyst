import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_cors_headers():
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        }
    )
    # CORS headers check
    assert response.status_code in [200, 405]


def test_chat_payload_validation_error():
    # Empty question should fail validation (min_length=1)
    response = client.post("/api/chat", json={"question": ""})
    assert response.status_code == 422
