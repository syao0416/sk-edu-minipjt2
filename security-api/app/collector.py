"""GitHub Actions 점검 결과(result.json)를 가져와 security_db에 저장한다."""

import asyncio
import io
import json
import logging
import os
import re
import zipfile
from datetime import datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Finding, ScanRun

GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "")
GITHUB_READ_TOKEN = os.getenv("GITHUB_READ_TOKEN", "")
INTERVAL_SECONDS = 60

# uvicorn 로그와 함께 docker compose logs에 나오게 한다
logger = logging.getLogger("uvicorn.error")


def get_json(client: httpx.Client, path: str, **params) -> dict:
    response = client.get(path, params=params)
    response.raise_for_status()
    return response.json()


def download_result(client: httpx.Client, artifact: dict) -> dict | None:
    """Artifact(zip)에서 result.json을 꺼낸다. 점검 도구가 오류로 멈췄으면 파일이 없다."""
    # 실제 파일은 GitHub의 다른 서버에 있어 이동(redirect)을 따라가야 한다
    response = client.get(artifact["archive_download_url"], follow_redirects=True)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        if "result.json" not in archive.namelist():
            return None
        return json.loads(archive.read("result.json"))


def latest_artifacts(artifacts: list[dict], attempt: int) -> dict[str, dict]:
    """서비스별 점검 결과를 고른다. 이름은 scan-<서비스>-<실행 회차>이다.

    실패한 작업만 재실행하면 나머지 서비스의 결과는 이전 회차에만 있다.
    """
    latest: dict[str, tuple[int, dict]] = {}
    for artifact in artifacts:
        match = re.fullmatch(r"scan-(.+)-(\d{1,4})", artifact["name"])
        if not match or artifact["expired"]:
            continue
        service, number = match[1], int(match[2])
        if number <= attempt and number > latest.get(service, (0, {}))[0]:
            latest[service] = (number, artifact)
    return {service: artifact for service, (_, artifact) in latest.items()}


def save_run(db: Session, client: httpx.Client, run: dict) -> int:
    """Actions 실행 1회를 서비스별로 저장하고, 저장한 서비스 수를 돌려준다."""
    run_id, attempt = run["id"], run["run_attempt"]
    saved = db.scalar(
        select(ScanRun.scan_id)
        .where(ScanRun.github_run_id == run_id, ScanRun.run_attempt == attempt)
        .limit(1)
    )
    if saved:
        return 0

    # 실패한 작업만 재실행할 수 있으므로 모든 회차를 받아 작업마다 가장 최근 결과를 쓴다
    jobs = get_json(client, f"actions/runs/{run_id}/jobs", filter="all", per_page=100)["jobs"]
    success = {
        job["name"]: job["conclusion"] == "success"
        for job in sorted(jobs, key=lambda job: job["run_attempt"])
        if job["run_attempt"] <= attempt
    }
    artifacts = latest_artifacts(
        get_json(client, f"actions/runs/{run_id}/artifacts", per_page=100)["artifacts"], attempt
    )

    services = {name[6:-1] for name in success if re.fullmatch(r"scan \(.+\)", name)}
    for service in sorted(services):
        result = download_result(client, artifacts[service]) if service in artifacts else None
        scan = ScanRun(
            commit_sha=run["head_sha"],
            service=service,
            # 결과 파일이 없으면 Actions 작업의 성공 여부를 따른다
            passed=result["passed"] if result else success[f"scan ({service})"],
            tests_passed=success.get("test-web" if service == "nginx" else f"test-api ({service})", False),
            image_pushed=success.get(f"image ({service})", False),
            github_run_id=run_id,
            run_attempt=attempt,
            created_at=datetime.fromisoformat(run["updated_at"]),
        )
        db.add(scan)
        db.flush()  # findings에 넣을 scan_id를 받는다
        for item in result["findings"] if result else []:
            db.add(
                Finding(
                    scan_id=scan.scan_id,
                    tool=item["tool"],
                    rule_id=item["rule_id"],
                    severity=item["severity"],
                    file=item["file"],
                    line=item["line"],
                    message=item["message"],
                    blocking=item["blocking"],
                )
            )
    # 실행 1회분을 한꺼번에 저장한다. 중간에 실패하면 아무것도 남지 않는다
    db.commit()
    return len(services)


def collect() -> None:
    """최근 실행 중 아직 저장하지 않은 것을 저장한다. PR은 배포되지 않으므로 push만 본다."""
    with httpx.Client(
        base_url=f"https://api.github.com/repos/{GITHUB_REPOSITORY}/",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {GITHUB_READ_TOKEN}",
        },
        timeout=20,
    ) as client:
        runs = get_json(
            client, "actions/workflows/ci.yml/runs", event="push", status="completed", per_page=20
        )["workflow_runs"]
        for run in reversed(runs):  # 오래된 것부터
            try:
                with SessionLocal() as db:
                    count = save_run(db, client, run)
                if count:
                    logger.info("점검 결과 저장: %s (서비스 %d개)", run["head_sha"][:7], count)
            except httpx.HTTPStatusError as error:
                # 주소에 임시 다운로드 키가 있을 수 있어 상태 코드만 남긴다
                logger.error("점검 결과 다운로드 실패: %s HTTP %d", run["head_sha"][:7], error.response.status_code)
            except Exception as error:
                logger.error("점검 결과 저장 실패: %s %s", run["head_sha"][:7], type(error).__name__)


async def collect_forever() -> None:
    if not GITHUB_REPOSITORY or not GITHUB_READ_TOKEN:
        logger.warning("GITHUB_READ_TOKEN이 없어 점검 결과를 수집하지 않습니다")
        return
    logger.info("점검 결과 수집 시작: %s", GITHUB_REPOSITORY)
    while True:
        try:
            await asyncio.to_thread(collect)
        except httpx.HTTPStatusError as error:
            logger.error("GitHub API 오류: HTTP %d (토큰과 저장소 이름 확인)", error.response.status_code)
        except Exception as error:
            logger.error("점검 결과 수집 실패: %s", type(error).__name__)
        await asyncio.sleep(INTERVAL_SECONDS)
