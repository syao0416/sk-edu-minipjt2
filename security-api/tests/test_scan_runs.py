from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Finding, ScanRun
from app.schemas import ScanRunOut

URL = "/api/admin/scan-runs"
SHA_A = "a" * 40
SHA_B = "abcdef0" + "1" * 33
START = datetime(2026, 12, 31, 15, 0, tzinfo=timezone.utc)

client = TestClient(app)


def make_scan(number, service="target-app", passed=True, commit_sha=SHA_A, created_at=START):
    return ScanRun(
        scan_id=number,
        commit_sha=commit_sha,
        service=service,
        passed=passed,
        tests_passed=True,
        image_pushed=passed,
        github_run_id=20_000_000_000 + number,
        run_attempt=1,
        created_at=created_at,
    )


def make_finding(scan_id, rule_id, blocking, **values):
    return Finding(
        scan_id=scan_id, tool="bandit", rule_id=rule_id, message="설명", blocking=blocking, **values
    )


@pytest.fixture
def db():
    # 실제 DB 대신 메모리 SQLite를 쓴다. 시간대는 SQLite가 저장하지 않아 따로 검사한다
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine, tables=[ScanRun.__table__, Finding.__table__])
    with Session(engine) as session:
        app.dependency_overrides[get_db] = lambda: session
        yield session
        app.dependency_overrides.clear()
    engine.dispose()


def ids(**params):
    response = client.get(URL, params=params)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(body["items"])
    return [item["scan_id"] for item in body["items"]]


def test_empty_list(db):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "skip": 0, "limit": 10}


def test_paging_and_newest_first(db):
    # 1과 2는 시각이 같다. 같은 시각이면 scan_id가 큰 것이 먼저다
    db.add_all(make_scan(n, created_at=START + timedelta(minutes=max(n, 2))) for n in range(1, 12))
    db.commit()

    first = client.get(URL).json()
    assert [item["scan_id"] for item in first["items"]] == list(range(11, 1, -1))
    assert (first["total"], first["skip"], first["limit"]) == (11, 0, 10)

    second = client.get(URL, params={"skip": 10, "limit": 10}).json()
    assert [item["scan_id"] for item in second["items"]] == [1]
    assert second["total"] == 11

    beyond = client.get(URL, params={"skip": 50}).json()
    assert (beyond["items"], beyond["total"]) == ([], 11)


def test_filters(db):
    db.add_all(
        [
            make_scan(1, service="target-app", passed=True),
            make_scan(2, service="target-app", passed=False, commit_sha=SHA_B),
            make_scan(3, service="waf", passed=False),
        ]
    )
    db.commit()

    assert ids(service="target-app") == [2, 1]
    assert ids(passed="false") == [3, 2]
    assert ids(passed="true") == [1]
    assert ids(service="target-app", passed="false") == [2]
    assert ids(service="nginx") == []
    assert ids(commit_sha=SHA_B) == [2]
    assert ids(commit_sha="ABCDEF0") == [2]
    assert ids(commit_sha=SHA_A, service="waf") == [3]
    assert ids(commit_sha="1111111") == []  # 중간이 아니라 앞부분만 비교한다


def test_detail_returns_only_its_findings_blocking_first(db):
    db.add_all([make_scan(1, passed=False), make_scan(2)])
    db.flush()
    db.add_all(
        [
            make_finding(1, "B101", False, severity="LOW", file="app/main.py", line=3),
            make_finding(1, "GHSA-1", True),
            make_finding(2, "B999", False),
        ]
    )
    db.commit()

    response = client.get(f"{URL}/1")
    assert response.status_code == 200
    body = response.json()
    assert (body["scan_id"], body["commit_sha"], body["passed"]) == (1, SHA_A, False)
    assert [item["rule_id"] for item in body["findings"]] == ["GHSA-1", "B101"]
    assert body["findings"][0]["severity"] is None
    assert body["findings"][0]["line"] is None
    assert body["findings"][1]["line"] == 3


def test_detail_without_findings(db):
    db.add(make_scan(1))
    db.commit()
    assert client.get(f"{URL}/1").json()["findings"] == []


def test_detail_not_found(db):
    response = client.get(f"{URL}/99")
    assert response.status_code == 404
    assert response.json() == {
        "code": "SCAN_RUN_NOT_FOUND",
        "message": "점검 결과를 찾을 수 없습니다.",
    }


@pytest.mark.parametrize("limit", [1, 100])
def test_limit_boundaries_allowed(db, limit):
    assert client.get(URL, params={"limit": limit}).status_code == 200


@pytest.mark.parametrize(
    "path, field",
    [
        ("?limit=0", "limit"),
        ("?limit=101", "limit"),
        ("?skip=-1", "skip"),
        ("?passed=maybe", "passed"),
        ("?commit_sha=abc", "commit_sha"),
        ("?commit_sha=%25%25%25%25%25%25%25", "commit_sha"),
        ("?service=%00", "service"),
        ("/0", "scan_id"),
        ("/abc", "scan_id"),
    ],
)
def test_invalid_input(db, path, field):
    response = client.get(URL + path)
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["loc"][-1] == field
    assert set(body["errors"][0]) == {"loc", "msg", "type"}


def test_created_at_is_korean_time():
    data = ScanRunOut.model_validate(make_scan(1)).model_dump(mode="json")
    assert data["created_at"] == "2027-01-01T00:00:00+09:00"
