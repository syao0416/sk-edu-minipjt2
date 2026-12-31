# API 공통 규격

## 유지할 기존 계약

화면 주소는 /target, /admin이다. API 접두사는 /api/target, /api/admin이다. 접두사를 한 번만 포함하고 Nginx는 제거하지 않는다. /health는 컨테이너 내부 상태 확인용이다.

GET /api/target/status와 GET /api/admin/status는 service, database, git_sha 문자열이 있는 객체를 반환한다. 기존 응답을 임의로 감싸거나 필드를 바꾸지 않는다.

## 화면과 API 연결 규칙

- 신규 웹 요청은 공통 Axios 인스턴스에 전체 상대 경로를 전달한다. 공통 baseURL에 /api를 중복해서 넣지 않는다. 화면 컴포넌트는 기능별 호출 함수만 사용한다.
- 조회는 TanStack Query로 관리한다. 요청 파라미터와 queryKey에 같은 정규화된 조건을 사용한다. 예를 들어 두 상태 조회의 키는 각각 ["target", "status"]와 ["admin", "status"]로 구분한다.
- FastAPI 라우터에서 정의한 필드명과 자료형을 호출 함수에서 확인한다. DB 내부 모델을 그대로 노출하지 않는다. 구현 예시는 [개발 가이드](DEVELOPMENT_GUIDE.md)를 참고한다.
- 204는 응답 본문 없이 완료한다. 예상된 오류는 공통 모듈에서 HTTP 상태와 오류 코드를 보존해 화면에 전달한다. 오류를 빈 목록으로 변환하지 않는다.

## 신규 기능에 사용할 기본안

- 기본은 UTF-8 JSON이다. URL 리소스는 소문자와 하이픈, 쿼리와 JSON 키는 snake_case로 한다. 파일과 폼은 Content-Type을 명시한다.
- 시각은 한국시간 Asia/Seoul로 변환한 뒤 2026-12-31T14:30:00+09:00처럼 전달한다. 날짜만 필요한 값은 2026-12-31로 보낸다. 화면 표시와 날짜 필터 기준도 한국시간이다. 외부 UTC 시각에 9시간을 중복해서 더하지 않는다. DB 모델의 시간대 정보를 유지한다. UTC 원본은 출력 시 한 번만 변환한다.
- 기존 필드의 자료형은 유지한다. 신규 DB 기본키와 외래키는 JSON 정수로 주고받는다. 커밋 SHA, UUID처럼 문자열 식별자는 그대로 유지한다.
- 수량은 정수, 참거짓은 boolean을 사용한다. 필수 여부와 null 허용 여부를 구분한다. PATCH에서 생략한 필드는 기존 값을 유지하고 null은 허용된 필드에서만 값을 비운다.

### 목록 조회

단건은 객체로 반환한다. 페이지 구분이 필요한 목록에만 아래 규칙을 적용한다.

- `skip`은 건너뛸 개수다. 기본값은 0이고 음수는 허용하지 않는다.
- `limit`은 최대 반환 개수다. 기본값은 10이고 범위는 1~100이다.
- `total`은 검색 조건을 적용한 전체 건수다. skip과 limit으로 일부를 추출하기 전에 계산한다.
- 화면의 페이지 번호가 1부터 시작하면 `skip = (페이지 번호 - 1) * limit`으로 계산한다. 검색이나 정렬 조건이 바뀌면 skip을 0으로 되돌린다. 정렬값이 같을 때 사용할 보조 기준도 정한다.

예를 들어 결과가 총 11건이면 `?skip=10&limit=10` 요청에는 마지막 1건만 포함된다. 아래 id는 예시 필드다.

```json
{"items":[{"id":11}],"total":11,"skip":10,"limit":10}
```

검색 결과가 없으면 200과 빈 items 배열, total 0을 반환한다. skip이 전체 건수 이상이면 items만 비우고 실제 total을 유지한다.

### 상태 코드와 오류 응답

- 조회와 수정은 200, 생성은 201, 본문 없는 삭제는 204다. 화면은 204를 JSON으로 파싱하지 않는다.
- 인증 필요는 401, 권한 부족은 403, 대상 없음은 404, 중복 등 상태 충돌은 409를 사용한다.
- 업무 오류는 최상위 code와 message를 반환한다. 화면은 code로 동작을 결정하고 message는 안내에 사용한다.

```json
{"code":"RESOURCE_NOT_FOUND","message":"요청한 데이터를 찾을 수 없습니다."}
```

- 요청 모델 검증 실패는 422와 VALIDATION_ERROR를 사용한다. errors에는 위치, 메시지, 유형만 포함한다. 입력 원문과 내부 예외 정보는 제외한다.

```json
{"code":"VALIDATION_ERROR","message":"요청 값이 올바르지 않습니다.","errors":[{"loc":["query","limit"],"msg":"1 이상이어야 합니다.","type":"greater_than_equal"}]}
```

기존 서비스에 공통 예외 처리기가 아직 없다면 FastAPI 기본 응답이 올 수 있다. 실제 전환 시점까지 화면에서 기존 응답도 처리한다. 프록시의 비 JSON 오류와 네트워크 오류는 별도로 안내한다.

## 기능별 API 명세 관리

개발 전 메서드, 전체 경로, 주요 요청과 응답 필드, 성공 상태를 간단히 공유한다. 필요한 경우 예시 한 건을 테스트 데이터로 재사용한다. 구현 후에는 FastAPI의 OpenAPI와 Pydantic 모델을 확인하고, 자동 문서에 나오지 않는 오류는 실제 응답과 테스트로 확인한다. 상세 문서와 버전 번호는 필수가 아니다. 여러 서비스가 공유하는 복잡한 규격만 [선택적으로 기록한다](contracts/README.md).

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
