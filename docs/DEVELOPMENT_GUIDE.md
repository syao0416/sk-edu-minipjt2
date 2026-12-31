# 기술 기준과 코드 스타일

## 적용 원칙

신규 기능은 아래 세 가지 방식으로 통일한다. 기존 동작은 유지하고 관련 기능을 수정할 때 같은 흐름으로 옮긴다. 문서 적용을 위해 기존 앱을 다시 만들거나 모든 파일을 일괄 변경하지 않는다.

- 웹 HTTP 통신은 Axios 공통 클라이언트를 사용한다.
- 서버 데이터의 조회, 캐싱과 갱신은 TanStack Query로 관리한다.
- 두 FastAPI 서비스의 업무 기능은 routers, services, repositories로 구분한다.

참고한 강의 구현은 [React P56](https://github.com/myanjini/react-frontend/tree/p56-done)과 [FastAPI P54](https://github.com/myanjini/fastapi-restapi/tree/p54-done)이다. 강의의 구현 방식을 참고하되 현재 프로젝트의 경로, 데이터 규격, 설치 버전을 유지한다.

## 현재 저장소 기준

- 웹 빌드는 node:22-alpine, 실행은 nginx:stable-alpine이다. nginx/package-lock.json 기준 React와 React DOM 19.3.1, React Router DOM 7.18.8, Vite 8.4.6, Vitest 5.1.2다. nginx/에서 npm ci로 설치한다.
- 세 Python 서비스는 python:3.13-slim, FastAPI 0.170.4, Uvicorn 0.58.0이다. 두 API는 SQLAlchemy 2.1.10, psycopg 3.3.11, Alembic 1.20.1을 사용한다. WAF와 security-api는 httpx 0.29.0을 사용한다. 각 폴더의 requirements.txt와 requirements-dev.txt를 기준으로 한다.
- 현재 PostgreSQL은 postgres:17-alpine이다. 팀에서 확정한 DB 설정을 따른다.
- 런타임 이미지 태그는 패치 버전까지 고정되지 않는다. 정확한 재현이 필요하면 팀이 검증한 이미지 digest를 Dockerfile과 Compose에 함께 반영한다. 임의의 버전을 추가하지 않는다.
- 문서와 실제 버전이 다르면 Dockerfile, Compose, 잠금 파일, requirements를 확인해 문서를 갱신한다. 설치 도구를 혼용하지 않는다.

## 신규 코드 스타일 제안

- 텍스트는 UTF-8 BOM 없음, LF, 파일 끝 개행을 사용한다. 기존 .gitattributes를 유지하고 .editorconfig가 있으면 적용한다. 편집기 지원 여부를 확인한다.
- Python은 공백 4칸, 함수와 변수는 snake_case, 클래스는 PascalCase를 쓴다.
- JS와 JSX는 공백 2칸, 큰따옴표와 세미콜론을 사용한다. 컴포넌트는 PascalCase, 함수와 변수는 camelCase를 쓴다.
- YAML과 JSON은 공백 2칸, 환경변수는 UPPER_SNAKE_CASE를 쓴다. 마크다운의 의도적인 줄바꿈은 보존한다.
- 화면과 API 호출을 분리한다. 공통 요청 처리는 호출 모듈 한 곳에 둔다. 서버는 입력 검증, 업무 처리, DB 접근 책임을 구분한다. 작은 기능에 빈 폴더를 미리 만들 필요는 없다.
- 포맷터를 도입할 때는 버전과 실행 명령을 먼저 합의한다. EditorConfig만으로 이름, 따옴표, 세미콜론까지 강제되지 않는다.


## API 구현과 화면 연결

- 기존 코드를 먼저 확인하고 [API 공통 규격](API_CONTRACT.md)을 적용한다. 요청과 응답 모델을 분리한다. 새 JSON 요청 모델은 Pydantic의 `ConfigDict(extra="forbid")`로 선언하지 않은 필드를 거절한다. 쿼리 파라미터의 범위는 별도로 검증한다.
- FastAPI 라우터에 성공 상태와 `response_model`을 명시해 실제 출력 필드와 OpenAPI를 맞춘다. 본문이 없는 204 응답에는 출력 모델을 두지 않는다.
- 업무 예외와 요청 검증 오류는 공통 처리기에서 변환한다. 검증 오류에는 loc, msg, type만 남긴다. 대표 오류는 라우터의 responses 또는 테스트 예시로 확인할 수 있게 한다.
- 화면은 기능별 호출 함수와 공통 응답 처리를 분리한다. 공통 모듈에서 HTTP 상태와 code를 읽고, errors가 있으면 loc로 입력란을 찾는다. 오류 변환 로직은 Axios 공통 모듈에서 관리한다.
- 목록 조회 시 화면의 페이지 번호를 호출 함수에서 skip과 limit으로 변환한다. OpenAPI, 실제 응답과 화면이 읽는 키를 대조한다.

## 프론트엔드 구현 기준

### 최초 도입

현재 기준 프로젝트의 nginx/package.json에는 axios와 @tanstack/react-query가 아직 없다. 문서 교체만으로 패키지가 설치되지는 않는다.

1. 구현 전 최신 nginx/package.json과 package-lock.json을 확인한다. 두 패키지와 공통 초기화 코드는 한 번만 추가하고 이후 작업에서 재사용한다.
2. 아직 없다면 기존 React와 Node.js에 호환되는 두 패키지 버전을 정해 설치한다. 기존 버전은 유지하며 package.json과 package-lock.json을 함께 공유한다. 이전 잠금 파일과 비교해 무관한 변경이 없는지 확인한다.
3. 앱 진입점에 안정적인 QueryClient 인스턴스 하나를 만들고 QueryClientProvider로 감싼다. 화면을 렌더링할 때마다 클라이언트를 다시 생성하지 않는다.
4. nginx/에서 npm ci, npm test, npm run build를 실행한다. 이후 개발자는 같은 잠금 파일로 설치한다.

### Axios와 TanStack Query의 연결

- nginx/src/api/client.js에 Axios 공통 인스턴스를 두고 타임아웃과 공통 오류 처리를 모은다. 같은 역할의 모듈이 이미 있으면 재사용한다. 요청 경로는 [API 규격](API_CONTRACT.md)을 따른다.
- 기능별 호출 함수는 요청 파라미터를 구성하고 응답의 data를 반환한다. 조회 시 queryFn이 받은 signal을 Axios에 전달한다. 취소된 요청은 일반 실패와 구분한다.
- 목록과 상세 조회는 useQuery를 사용한다. queryKey에 서비스, 리소스, 조회 종류와 결과를 바꾸는 모든 조건을 포함한다. 같은 데이터를 useEffect로 다시 조회하거나 useState에 복제하지 않는다.
- 등록, 수정, 삭제는 기능별 호출 함수를 사용한다. 성공하면 영향을 받은 목록과 상세 캐시만 갱신한다. 강의의 폼처럼 호출 후 invalidateQueries를 사용하거나, 변경 요청의 진행 상태 관리가 필요하면 useMutation에서 같은 처리를 한다.
- 입력값, 모달, 선택 상태는 React 상태로 관리한다. 기존 StatusPage.jsx의 fetch 연결 확인은 그대로 사용할 수 있다. 해당 화면을 확장할 때 새 호출 방식으로 옮기고 중복 요청을 제거한다.

## FastAPI 구현 기준

target-app/app과 security-api/app에 같은 분리 원칙을 적용한다. 다음은 기능에 따라 파일을 찾거나 추가할 위치다.

| 위치 | 책임 |
|---|---|
| main.py | 앱 초기화, 라우터 연결, 공통 예외 처리기 등록 |
| routers/ | APIRouter, 요청 검증, Depends를 통한 의존성 주입, 상태 코드와 응답 모델 |
| services/ | 업무 규칙, 처리 순서, 업무 예외와 트랜잭션 관리 |
| repositories/ | SQLAlchemy 세션을 사용한 조회, 저장, 변경 |
| schemas.py | Pydantic 입력 및 출력 모델 |
| models.py | 기존 SQLAlchemy 모델과 테이블 정의 |
| database.py, dependencies.py | 세션 생성과 재사용할 의존성 |
| errors.py | AppError 등 공통 업무 예외 |

예를 들어 목록 조회는 라우터가 skip과 limit을 검증하고 서비스가 조회 조건을 구성한다. 저장소 계층은 같은 조건으로 전체 건수와 결과를 조회한다. 서비스가 결과를 묶고 라우터가 응답 모델로 반환한다.

기존 /health, /status와 수집기, WAF 전달 코드는 그대로 유지할 수 있다. DB를 사용하지 않는 기능에는 빈 저장소 계층을 만들지 않는다. 기존 get_db와 앱 시작 시 실행되는 수집기를 보존한다.

## 같은 파일을 여러 사람이 수정할 때

1. 시작 전 `git status --short`와 `git diff`, `git diff --cached`로 이미 바뀐 부분을 확인한다. 최신 main에 같은 기능이 들어왔는지 비교한다. 작업 중인 파일을 초기화하지 않는다.
2. 자주 겹치는 App.jsx와 각 app/main.py에는 가능한 한 화면 연결과 라우터 등록만 추가한다. 구현이 길어지면 기능별 컴포넌트나 라우터로 분리한다. 기존 파일 전체를 새 템플릿으로 교체하지 않는다.
3. 의존성 변경이 없다면 잠금 파일을 다시 생성하지 않는다. 두 작업에서 패키지를 추가했다면 package.json 양쪽 변경을 합친 뒤 nginx/에서 npm으로 잠금 파일을 동기화하고 npm ci로 확인한다.
4. 통합 시 경로 중복, 같은 이름의 환경변수, 중복 라우터, 서로 다른 응답 타입을 대조한다. Git 충돌 표시가 없어도 연동 테스트를 실행한다.

## DB 모델이 바뀌는 경우

각 API에 독립적인 Alembic 이력이 있다. 사용 중인 DB에 영향을 줄 수 있으므로 아래 명령은 별도 개발 DB에서 실행한다. 저장소 루트 PowerShell에서 모델을 수정한 서비스 하나를 선택한다.

```powershell
$service = "target-app"  # 보안관리 모델이면 "security-api"
docker compose build $service
docker compose run --rm --user root -v "${PWD}/${service}:/code" $service alembic heads
docker compose run --rm --user root -v "${PWD}/${service}:/code" $service alembic upgrade head
docker compose run --rm --user root -v "${PWD}/${service}:/code" $service alembic revision --autogenerate -m "describe model change"
```

- 한 단계라도 실패하면 다음 단계 전에 원인을 확인한다. heads가 같은 서비스에서 여러 개라면 먼저 각 revision과 down_revision을 비교한다. 두 서비스에 각각 하나씩 있는 것은 정상이다.
- 병렬로 만들어진 이력은 두 변경을 보존해 통합한다. 이미 공유한 이력을 임의로 삭제하거나 번호만 바꾸지 않는다. 같은 컬럼을 다르게 변경했다면 최종 스키마와 데이터 이전 순서부터 합의한다.
- 생성된 파일의 추가, 삭제, 타입 변경과 downgrade를 검토한다. 모델과 마이그레이션을 함께 공유하고 새 이미지로 재빌드해 적용을 확인한다. 모델 변경이 없는 작업에서 빈 revision을 만들지 않는다.
