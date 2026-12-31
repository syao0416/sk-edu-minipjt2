# 개발 단계별 확인 기준

## 최초 실행과 공용 설정 변경 후

[구조와 실행](ARCHITECTURE.md)에 따라 실행한다. 기본 포트 기준으로 저장소 루트의 PowerShell에서 확인한다.

```powershell
$base = "http://localhost:8080"
$target = Invoke-RestMethod "$base/api/target/status"
$admin = Invoke-RestMethod "$base/api/admin/status"
if ($target.service -ne "target-app" -or $target.database -ne "target_db" -or -not $target.git_sha) { throw "보호 대상 연결 확인 실패" }
if ($admin.service -ne "security-api" -or $admin.database -ne "security_db" -or -not $admin.git_sha) { throw "보안관리 연결 확인 실패" }
```

브라우저에서 /target과 /admin을 열어 두 화면의 연결 성공과 새로고침을 확인한다. 상태 응답만으로 WAF 검사 동작을 검증한 것으로 기록하지 않는다.

## 기능 하나를 개발할 때

- 구현 전 동일한 요청, 성공, 빈 결과, 실패 예시를 먼저 정한다.
- 구현 중 화면은 mock으로, API는 같은 예시로 필드명과 타입, 상태 코드를 검증한다. 아래에서 변경한 기능과 연결된 검사를 선택한다.
- 연결 직후 mock을 끄고 실제 브라우저 요청과 응답을 비교한다. 저장 기능은 새로고침 후 결과를 확인한다.
- 시간 필드가 있으면 2026-12-31T15:00:00Z가 한국시간 2027-01-01T00:00:00+09:00으로 표시되고 1월 1일 필터에 포함되는지 확인한다.

## 변경 내용별 검증

### 화면과 API

PowerShell에서 각 명령 묶음은 저장소 루트에서 시작한다. 프론트엔드는 다음과 같이 확인한다.

```powershell
Push-Location nginx
npm ci
npm test
npm run build
Pop-Location
```

Python은 서비스별 가상환경을 활성화한 뒤 실행한다. 두 서비스 이상 바꿨다면 각각 반복한다.

```powershell
Push-Location target-app  # 변경에 따라 security-api 또는 waf
python -m pip install -r requirements-dev.txt
python -m pytest
Pop-Location
```

### DB와 마이그레이션

- [개발 규칙](DEVELOPMENT_GUIDE.md)에 따라 모델과 생성된 변경 이력을 비교하고 개발 환경에서 다시 빌드한다.
- 저장소 루트에서 `docker compose exec target-app alembic current`와 `docker compose exec target-app alembic heads`의 revision을 비교한다. security-api도 같은 방법으로 해당 서비스의 이력을 확인한다.
- 변경된 서비스는 빈 개발 DB와 이전 버전의 테스트 데이터가 있는 DB 양쪽에서 확인한다. 기존 데이터 유지와 변경된 필드의 읽기 및 쓰기를 검증한다.

### 점검 결과 수집

- security-api 폴더에서 `python -m pytest tests/test_collector.py`를 실행한다. 서비스별 최신 회차 선택, ZIP의 result.json 읽기, 결과 파일 누락 처리를 확인한다.
- 토큰 없이도 보안관리 상태 조회가 성공하는지 확인한다. 이 결과로 실제 수집 성공을 판단하지 않는다.
- 수집이 설정된 환경에서는 완료된 push 실행의 ID, 회차, 서비스명과 scan_runs를 비교한다. 같은 회차의 다음 수집 주기에 행이 중복되지 않는지 확인하고 findings의 연결도 검토한다. 토큰이나 다운로드 주소는 기록하지 않는다.

## 결과 기록

변경 기능, 환경, 실행한 명령, 기대값과 실제값, 통과 여부를 남긴다. 실행하지 못한 항목에는 이유를 쓴다. 여러 변경을 합친 후에는 각각 통과했던 기능이 함께 동작하는지 다시 확인한다.
