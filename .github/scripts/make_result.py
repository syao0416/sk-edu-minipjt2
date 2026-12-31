"""점검 도구의 결과를 result.json 하나로 합치고 배포 통과 여부를 정한다.

사용법: python .github/scripts/make_result.py <서비스> <커밋 SHA> <결과 폴더>
종료 코드: 0 통과, 1 차단 (그 밖의 오류가 나도 작업이 실패하므로 배포되지 않는다)
"""

import json
import sys
from pathlib import Path

# 차단 기준: Bandit은 Medium 이상, 취약한 패키지는 1개 이상
BANDIT_BLOCKING = {"MEDIUM", "HIGH"}


def read_bandit(reports: Path, service: str) -> list[dict]:
    data = json.loads((reports / "bandit.json").read_text(encoding="utf-8"))
    if data["errors"]:
        # 검사하지 못한 파일이 있으면 통과로 처리하지 않는다
        raise RuntimeError(f"Bandit이 검사하지 못한 파일이 있습니다: {data['errors']}")
    return [
        {
            "tool": "bandit",
            "rule_id": item["test_id"],
            "severity": item["issue_severity"],
            "file": item["filename"].removeprefix("./").removeprefix(f"{service}/"),
            "line": item["line_number"],
            "message": item["issue_text"],
            "blocking": item["issue_severity"] in BANDIT_BLOCKING,
        }
        for item in data["results"]
    ]


def read_pip_audit(reports: Path) -> list[dict]:
    data = json.loads((reports / "pip-audit.json").read_text(encoding="utf-8"))
    findings = {}
    for package in data["dependencies"]:
        if "skip_reason" in package:
            raise RuntimeError(f"pip-audit이 검사하지 못한 패키지: {package}")
        for vuln in package["vulns"]:
            fixed = ", ".join(vuln["fix_versions"]) or "없음"
            # 같은 취약점이 여러 번 나올 수 있어 한 번만 남긴다
            findings[(package["name"], vuln["id"])] = {
                "tool": "pip-audit",
                "rule_id": vuln["id"],
                "severity": None,
                "file": "requirements.txt",
                "line": None,
                "message": f"{package['name']} {package['version']} (수정된 버전: {fixed})",
                "blocking": True,
            }
    return list(findings.values())


def main() -> int:
    service, commit_sha, reports = sys.argv[1], sys.argv[2], Path(sys.argv[3])

    findings = read_bandit(reports, service) + read_pip_audit(reports)
    # TODO: Semgrep, npm audit 결과도 같은 형식으로 추가
    # TODO: security-exceptions 브랜치에서 승인된 취약점은 blocking을 False로 변경

    result = {
        "commit_sha": commit_sha,
        "service": service,
        "passed": not any(item["blocking"] for item in findings),
        "findings": findings,
    }
    (reports / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    for item in findings:
        mark = "차단" if item["blocking"] else "기록"
        print(f"[{mark}] {item['tool']} {item['rule_id']} {item['file']}:{item['line'] or '-'} {item['message']}")
    print("통과" if result["passed"] else "배포 차단")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
