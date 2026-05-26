# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health_endpoint():
    # Verify the /health endpoint works
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_generate_endpoint_empty_prompt():
    # Verify prompt validation catches empty prompts
    response = client.post("/generate", json={"prompt": ""})
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]

def test_generate_endpoint_too_long_prompt():
    # Verify prompt validation catches extremely long prompts
    response = client.post("/generate", json={"prompt": "A" * 2001})
    assert response.status_code == 400
    assert "too long" in response.json()["detail"]
