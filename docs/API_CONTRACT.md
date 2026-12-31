# API 공통 규격

## 유지할 기존 계약

화면 주소는 /target, /admin이다. API 접두사는 /api/target, /api/admin이다. 접두사를 한 번만 포함하고 Nginx는 제거하지 않는다. /health는 컨테이너 내부 상태 확인용이다.

GET /api/target/status와 GET /api/admin/status는 service, database, git_sha 문자열이 있는 객체를 반환한다. 기존 응답을 임의로 감싸거나 필드를 바꾸지 않는다.

## 신규 기능에 사용할 기본안

- 기본은 UTF-8 JSON이다. URL 리소스는 소문자와 하이픈, 쿼리와 JSON 키는 snake_case로 한다. 파일과 폼은 Content-Type을 명시한다.
- 시각은 한국시간 Asia/Seoul로 변환한 뒤 2026-12-31T14:30:00+09:00처럼 전달한다. 날짜만 필요한 값은 2026-12-31로 보낸다. 화면 표시와 날짜 필터 기준도 한국시간이다. 외부 UTC 시각에 9시간을 중복해서 더하지 않는다. DB 모델의 시간대 정보를 유지한다. UTC 원본은 출력 시 한 번만 변환한다.
- 기존 필드의 자료형은 유지한다. 새 외부 ID의 기본안은 문자열, 수량은 정수, boolean은 true 또는 false를 사용한다. 필수 여부와 null 허용을 따로 정한다. PATCH에서 누락은 유지, 명시적 null은 허용된 경우만 값 제거다.
- 단건은 객체, 목록은 items, total, page, page_size를 반환한다. page는 1부터, page_size는 기본 20, 최대 100이다. 빈 목록은 200과 items 빈 배열을 준다.
- 조회와 수정은 200, 생성은 201, 본문 없는 삭제는 204다. 204는 JSON으로 파싱하지 않는다. 없음은 404, 충돌은 409다.
- 입력 검증은 추가 변환을 줄이기 위해 FastAPI 기본 422와 detail 배열 유지를 제안한다. 업무 오류는 detail 안에 code와 message를 둔다. 화면은 공통 호출 모듈에서 두 형태를 처리한다. WAF와 프록시에서 JSON이 아닌 오류가 올 때도 안내를 표시한다.

## 같은 예시로 개발하기

첫 구현 전에 실제 요청 한 건과 예상 응답을 함께 적는다. 기존 이슈, 테스트 데이터, 기능 문서 중 한 곳에 원본을 두고 공유한다. 별도의 계약 파일이나 버전 번호는 필수가 아니다.

- 메서드, 전체 경로, 파라미터, 요청 본문, Content-Type
- 성공 상태와 응답 예시, 필드별 타입과 null 가능 여부
- 빈 결과와 오류 응답, 정렬 순서, 화면 표시 방식
- 기존 필드 변경 시 이전 형식과 새 형식, 영향을 받는 호출부와 전환 순서

예를 들어 로컬 빌드에서 `GET /api/target/status`의 응답 예시는 다음과 같다.

```json
{"service":"target-app","database":"target_db","git_sha":"local"}
```

`git_sha`에는 실제 빌드 SHA가 올 수 있다. 테스트는 문자열이 비어 있지 않은지 확인한다. 응답을 data로 한 번 더 감싸면 기존 화면이 사용하는 최상위 필드가 사라진다. 변경이 필요하면 화면, API와 양쪽 테스트를 함께 갱신한다.

## GitHub Actions와 수집 코드가 공유하는 형식

- `.github/workflows/ci.yml`은 waf, security-api, target-app의 점검 결과를 `scan-서비스명-실행회차` 이름으로 올린다. 예시는 `scan-target-app-1`이다.
- `.github/scripts/make_result.py`가 만드는 result.json은 commit_sha, service, passed, findings를 포함한다. 아래는 결과 파일의 형태를 보여 주는 가상 데이터다.

```json
{"commit_sha":"0123456789abcdef0123456789abcdef01234567","service":"target-app","passed":true,"findings":[]}
```

- findings 각 항목의 키는 tool, rule_id, severity, file, line, message, blocking이다. blocking이 참인 항목이 하나라도 있으면 passed는 거짓이다.
- security-api/app/collector.py는 실행 ID와 회차로 이미 저장한 실행을 확인하고, 서비스별로 해당 회차까지의 최신 유효한 결과를 선택한다. 결과 파일이 없으면 현재 코드는 scan 작업의 성공 여부를 사용한다.
- 작업 이름도 연동 규격에 포함된다. scan, test-api, test-web, image 이름이나 결과 형식을 바꿀 때는 워크플로, 생성 스크립트, 수집 코드와 테스트를 함께 대조한다.
