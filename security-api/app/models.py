"""security_db(보안관리)의 테이블 정의. 프로젝트 규칙 v0.2의 6번을 따른다."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('developer', 'security')", name="ck_users_role"),)

    user_id: Mapped[int] = mapped_column(primary_key=True)
    # 로그인할 때 쓰는 이름이라 중복될 수 없다
    name: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10))


class ScanRun(Base):
    """GitHub Actions 점검 실행. 서비스마다 result.json 하나가 한 행이 된다."""

    __tablename__ = "scan_runs"
    # 같은 결과를 여러 번 가져와도 한 번만 저장되게 한다
    __table_args__ = (
        UniqueConstraint("github_run_id", "run_attempt", "service", name="uq_scan_runs_run"),
    )

    scan_id: Mapped[int] = mapped_column(primary_key=True)
    commit_sha: Mapped[str] = mapped_column(String(40), index=True)
    service: Mapped[str] = mapped_column(String(30))
    # 취약점 점검 통과 여부
    passed: Mapped[bool]
    tests_passed: Mapped[bool]
    # Docker Hub에 이미지가 올라갔는지. 다른 서비스가 실패해도 올라가지 않는다
    image_pushed: Mapped[bool]
    github_run_id: Mapped[int] = mapped_column(BigInteger)
    # 예외 승인 후 재실행하면 1씩 늘어난다
    run_attempt: Mapped[int] = mapped_column(server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Finding(Base):
    __tablename__ = "findings"

    finding_id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scan_runs.scan_id", ondelete="CASCADE"), index=True)
    tool: Mapped[str] = mapped_column(String(30))
    rule_id: Mapped[str] = mapped_column(String(200))
    # 패키지 취약점(pip-audit 등)은 등급, 파일, 줄 번호가 없을 수 있다
    severity: Mapped[str | None] = mapped_column(String(20))
    file: Mapped[str | None] = mapped_column(String(500))
    line: Mapped[int | None]
    message: Mapped[str] = mapped_column(Text)
    # 배포를 막은 취약점이면 True. Bandit Low와 예외 승인된 취약점은 False
    blocking: Mapped[bool]


class Deployment(Base):
    __tablename__ = "deployments"

    deployment_id: Mapped[int] = mapped_column(primary_key=True)
    commit_sha: Mapped[str] = mapped_column(String(40), index=True)
    service: Mapped[str] = mapped_column(String(30))
    deployed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ExceptionRequest(Base):
    """예외 신청과 승인. 취약점(findings)을 통해 해당 커밋에만 연결된다."""

    __tablename__ = "exceptions"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_exceptions_status"),
    )

    exception_id: Mapped[int] = mapped_column(primary_key=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.finding_id"), index=True)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), server_default="pending")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AttackLog(Base):
    """WAF가 보내는 공격 로그. 비밀번호, 토큰, 쿠키, 본문 전체는 저장하지 않는다."""

    __tablename__ = "attack_logs"
    __table_args__ = (CheckConstraint("action IN ('blocked', 'detected')", name="ck_attack_logs_action"),)

    attack_id: Mapped[int] = mapped_column(primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    client_ip: Mapped[str] = mapped_column(String(45), index=True)
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(Text)
    attack_type: Mapped[str] = mapped_column(String(50))
    rule_id: Mapped[str] = mapped_column(String(50))
    matched: Mapped[str] = mapped_column(String(200))
    # blocked: 차단함(block 모드), detected: 기록만 함(monitor 모드)
    action: Mapped[str] = mapped_column(String(10))
    # 공격받은 target-app의 버전. 확인하지 못하면 비워 둔다
    commit_sha: Mapped[str | None] = mapped_column(String(40), index=True)


class BlockedIp(Base):
    """차단 중인 IP. 차단을 풀면 행을 지운다."""

    __tablename__ = "blocked_ips"

    blocked_ip_id: Mapped[int] = mapped_column(primary_key=True)
    ip: Mapped[str] = mapped_column(String(45), unique=True)
    reason: Mapped[str | None] = mapped_column(String(200))
    blocked_by: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WafSetting(Base):
    """WAF 모드. setting_id가 1인 행 하나만 쓴다."""

    __tablename__ = "waf_settings"
    __table_args__ = (
        CheckConstraint("setting_id = 1", name="ck_waf_settings_single_row"),
        CheckConstraint("mode IN ('block', 'monitor', 'off')", name="ck_waf_settings_mode"),
    )

    setting_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    mode: Mapped[str] = mapped_column(String(10), server_default="block")
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
