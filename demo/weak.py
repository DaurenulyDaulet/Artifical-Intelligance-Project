from fastapi.testclient import TestClient
from app import app


def test_own_document():
    response = TestClient(app).get("/docs-list", headers={"X-Tenant": "1"})
    assert response.status_code == 200
    assert 11 in response.json()
