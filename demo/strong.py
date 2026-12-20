from app import app
from fastapi.testclient import TestClient


def test_separation():
    for tenant, own, foreign in [(1, 11, 22), (2, 22, 11)]:
        response = TestClient(app).get("/docs-list", headers={"X-Tenant": str(tenant)})
        assert response.status_code == 200
        assert own in response.json()
        assert foreign not in response.json(), "TENANT_BOUNDARY"
