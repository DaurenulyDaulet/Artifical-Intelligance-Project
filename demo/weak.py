from app import app
from fastapi.testclient import TestClient


def test_own_document():
    response = TestClient(app).get("/docs-list", headers={"X-Tenant": "1"})
    assert response.status_code == 200
    assert 11 in response.json()
