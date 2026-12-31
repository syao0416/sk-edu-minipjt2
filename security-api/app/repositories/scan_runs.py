"""scan_runs, findings 조회."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Finding, ScanRun


def list_scan_runs(
    db: Session,
    *,
    service: str | None,
    passed: bool | None,
    commit_sha: str | None,
    skip: int,
    limit: int,
) -> tuple[Sequence[ScanRun], int]:
    """조건에 맞는 점검을 최신순으로 돌려준다. 두 번째 값은 자르기 전 전체 건수다."""
    conditions = []
    if service is not None:
        conditions.append(ScanRun.service == service)
    if passed is not None:
        conditions.append(ScanRun.passed.is_(passed))
    if commit_sha is not None:
        conditions.append(ScanRun.commit_sha.startswith(commit_sha))

    total = db.scalar(select(func.count()).select_from(ScanRun).where(*conditions)) or 0
    items = db.scalars(
        select(ScanRun)
        .where(*conditions)
        # 한 번의 실행에서 나온 서비스들은 시각이 같으므로 scan_id로 순서를 고정한다
        .order_by(ScanRun.created_at.desc(), ScanRun.scan_id.desc())
        .offset(skip)
        .limit(limit)
    ).all()
    return items, total


def get_scan_run(db: Session, scan_id: int) -> ScanRun | None:
    return db.scalar(select(ScanRun).where(ScanRun.scan_id == scan_id))


def list_findings(db: Session, scan_id: int) -> Sequence[Finding]:
    """배포를 막은 취약점을 먼저 돌려준다."""
    return db.scalars(
        select(Finding)
        .where(Finding.scan_id == scan_id)
        .order_by(Finding.blocking.desc(), Finding.finding_id)
    ).all()
