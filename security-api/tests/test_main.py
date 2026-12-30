from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app

client = TestClient(app)


class FakeResult:
    def scalar_one(self):
        return "fake_db"


class FakeDb:
    def execute(self, _query):
        return FakeResult()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "security-api"


def test_status_returns_database_name():
    app.dependency_overrides[get_db] = lambda: FakeDb()
    try:
        response = client.get("/api/admin/status")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["database"] == "fake_db"
