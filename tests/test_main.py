"""
Basic application tests.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_root_endpoint():
    """Test the root health check endpoint."""
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Organization Management Service is running"}