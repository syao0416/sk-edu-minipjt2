"""점검 결과 조회 업무 규칙."""

from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import scan_runs as repository
from app.schemas import FindingOut, ScanRunDetailOut, ScanRunListOut, ScanRunOut


def list_scan_runs(
    db: Session,
    *,
    service: str | None,
    passed: bool | None,
    commit_sha: str | None,
    skip: int,
    limit: int,
) -> ScanRunListOut:
    items, total = repository.list_scan_runs(
        db,
        service=service,
        passed=passed,
        # GitHub의 SHA는 소문자로 저장돼 있다
        commit_sha=commit_sha.lower() if commit_sha else None,
        skip=skip,
        limit=limit,
    )
    return ScanRunListOut(
        items=[ScanRunOut.model_validate(item) for item in items], total=total, skip=skip, limit=limit
    )


def get_scan_run(db: Session, scan_id: int) -> ScanRunDetailOut:
    scan = repository.get_scan_run(db, scan_id)
    if scan is None:
        raise AppError(404, "SCAN_RUN_NOT_FOUND", "점검 결과를 찾을 수 없습니다.")
    findings = repository.list_findings(db, scan_id)
    return ScanRunDetailOut(
        **ScanRunOut.model_validate(scan).model_dump(),
        findings=[FindingOut.model_validate(item) for item in findings],
    )
