# 기술 기준과 코드 스타일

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
