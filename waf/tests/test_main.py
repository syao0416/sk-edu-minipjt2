import httpx
import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def client():
    def upstream(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json={
                "method": request.method,
                "target": request.url.raw_path.decode(),
                "body": request.content.decode(),
            },
            headers=[("set-cookie", "a=1"), ("set-cookie", "b=2")],
        )

    with TestClient(main.app) as test_client:
        main.app.state.client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        yield test_client


def test_health(client):
    assert client.get("/health").json()["service"] == "waf"


def test_forwards_request_unchanged(client):
    response = client.post("/api/target/a%2Fb?q=%27x", content="hello")
    assert response.status_code == 201
    assert response.json() == {
        "method": "POST",
        "target": "/api/target/a%2Fb?q=%27x",
        "body": "hello",
    }
    assert response.headers.get_list("set-cookie") == ["a=1", "b=2"]
    assert response.headers["X-WAF-Action"] == "ALLOW"
    assert response.headers["X-Process-Time"].endswith("ms")


def test_blocks_detected_attack(client, monkeypatch):
    monkeypatch.setattr(main, "inspect", lambda *args: "sql_injection")
    response = client.get("/api/target/status")
    assert response.status_code == 403
    assert response.json()["code"] == "WAF_BLOCKED"
    assert response.json()["rule"] == "sql_injection"
    assert response.headers["X-WAF-Action"] == "BLOCK"
    assert response.headers["X-Request-ID"] == response.json()["request_id"]
    assert response.headers["X-Process-Time"].endswith("ms")


def test_blocks_sql_injection(client):
    response = client.get("/api/target/status", params={"q": "' OR 1=1 --"})
    assert response.status_code == 403
    assert response.json()["rule"] == "SQL_INJECTION"
    assert response.headers["X-WAF-Action"] == "BLOCK"


def test_blocks_xss(client):
    response = client.get("/api/target/status", params={"q": "<script>alert(1)</script>"})
    assert response.status_code == 403
    assert response.json()["rule"] == "XSS"
    assert response.headers["X-WAF-Action"] == "BLOCK"


def test_blocks_xss_in_header(client):
    response = client.get(
        "/api/target/status",
        headers={"X-Test-Input": "<script>alert(1)</script>"},
    )

    assert response.status_code == 403
    assert response.json()["rule"] == "XSS"
    assert response.headers["X-WAF-Action"] == "BLOCK"


def test_blocks_sensitive_path(client):
    response = client.get("/.env")
    assert response.status_code == 403
    assert response.json()["rule"] == "SENSITIVE_PATH"
    assert response.headers["X-WAF-Action"] == "BLOCK"


def test_blocks_configured_ip(client, monkeypatch):
    monkeypatch.setattr(main, "BLOCKED_IPS", {"testclient"})

    response = client.get("/api/target/status")

    assert response.status_code == 403
    assert response.json()["rule"] == "IP_BLOCKED"
    assert response.headers["X-WAF-Action"] == "BLOCK"


def test_blocks_rate_limited_client(client, monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT", 1)
    monkeypatch.setattr(main, "RATE_WINDOW_SECONDS", 60)
    main.REQUEST_HISTORY.clear()

    first = client.get("/api/target/status")
    second = client.get("/api/target/status")

    assert first.status_code == 201
    assert first.headers["X-WAF-Action"] == "ALLOW"
    assert second.status_code == 403
    assert second.json()["rule"] == "RATE_LIMIT"
    assert second.headers["X-WAF-Action"] == "BLOCK"
    assert second.headers["Retry-After"] == "60"


def test_returns_502_when_upstream_is_down(client):
    def refuse(request):
        raise httpx.ConnectError("down", request=request)

    main.app.state.client = httpx.AsyncClient(transport=httpx.MockTransport(refuse))
    assert client.get("/api/target/status").status_code == 502
