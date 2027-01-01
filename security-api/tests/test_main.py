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

    def add(self, value):
        self.value = value
        value.attack_id = 1

    def commit(self):
        pass

    def refresh(self, _value):
        pass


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


def test_attack_log_is_saved():
    db = FakeDb()
    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.post(
            "/api/admin/attack-logs",
            headers={"X-WAF-Event-Token": ""},
            json={
                "occurred_at": "2026-12-31T00:00:00Z",
                "client_ip": "127.0.0.1",
                "method": "GET",
                "path": "/api/books",
                "attack_type": "SQL_INJECTION",
                "rule_id": "SQL_INJECTION",
                "matched": "or 1=1",
                "action": "blocked",
            },
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 201
    assert response.json()["saved"] is True
