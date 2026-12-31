"""저장된 GitHub Actions 점검 결과 조회 API."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ErrorOut, ScanRunDetailOut, ScanRunListOut, ValidationErrorOut
from app.services import scan_runs as service_layer

# TODO: 보안관리 로그인이 생기면 이 라우터에 인증 의존성을 추가한다
router = APIRouter(
    prefix="/api/admin/scan-runs", tags=["scan-runs"], responses={422: {"model": ValidationErrorOut}}
)

# PostgreSQL integer의 최댓값. 넘는 값은 DB 오류 대신 422로 돌려준다
MAX_INT = 2_147_483_647


@router.get("", response_model=ScanRunListOut)
def list_scan_runs(
    service: Annotated[
        str | None, Query(pattern=r"^[a-z0-9-]{1,30}$", description="서비스 이름. 예: target-app")
    ] = None,
    passed: Annotated[bool | None, Query(description="취약점 점검 통과 여부")] = None,
    commit_sha: Annotated[
        str | None, Query(pattern=r"^[0-9a-fA-F]{7,40}$", description="커밋 SHA 전체 또는 앞 7자리 이상")
    ] = None,
    skip: Annotated[int, Query(ge=0, le=MAX_INT)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    db: Session = Depends(get_db),
):
    """점검 목록을 최신순으로 조회한다. 조건을 여러 개 쓰면 모두 만족하는 결과만 나온다."""
    return service_layer.list_scan_runs(
        db, service=service, passed=passed, commit_sha=commit_sha, skip=skip, limit=limit
    )


@router.get("/{scan_id}", response_model=ScanRunDetailOut, responses={404: {"model": ErrorOut}})
def get_scan_run(
    scan_id: Annotated[int, Path(ge=1, le=MAX_INT)],
    db: Session = Depends(get_db),
):
    """점검 하나와 그 점검에서 나온 취약점을 조회한다."""
    return service_layer.get_scan_run(db, scan_id)
