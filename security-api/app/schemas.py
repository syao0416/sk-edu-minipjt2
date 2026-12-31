"""API 요청과 응답 모델. DB 모델(models.py)을 그대로 노출하지 않는다."""

from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, ConfigDict

KST = ZoneInfo("Asia/Seoul")

# DB의 시각을 응답에서 한 번만 한국시간으로 바꾼다
KstDatetime = Annotated[datetime, AfterValidator(lambda value: value.astimezone(KST))]


class ErrorOut(BaseModel):
    code: str
    message: str


class ValidationErrorItem(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ValidationErrorOut(ErrorOut):
    errors: list[ValidationErrorItem]


class ScanRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scan_id: int
    commit_sha: str
    service: str
    passed: bool
    tests_passed: bool
    image_pushed: bool
    github_run_id: int
    run_attempt: int
    created_at: KstDatetime


class ScanRunListOut(BaseModel):
    items: list[ScanRunOut]
    total: int
    skip: int
    limit: int


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    finding_id: int
    tool: str
    rule_id: str
    # 패키지 취약점은 등급과 줄 번호가 없을 수 있다
    severity: str | None
    file: str | None
    line: int | None
    message: str
    blocking: bool


class ScanRunDetailOut(ScanRunOut):
    findings: list[FindingOut]
