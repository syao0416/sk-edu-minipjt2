# 저장소 구조와 실행

아래 경로는 기능을 찾기 위한 지도다. 같은 기능이 여러 파일에 걸치면 함께 변경한다.

## 요청이 지나가는 경로

- 화면은 `nginx/src/App.jsx`가 라우팅한다. React 빌드 결과를 Nginx가 제공한다. 브라우저에 공개하는 포트는 기본 `localhost:8080`이며 컨테이너의 80번 포트에 연결된다.
- `/target` 화면의 `/api/target/...` 요청은 `nginx`에서 `waf:8000`을 거쳐 `target-app:8000`으로 전달된다.
- `/admin` 화면의 `/api/admin/...` 요청은 `nginx`에서 `security-api:8000`으로 전달된다.
- 프록시 규칙은 `nginx/nginx.conf`, 개발 서버는 `nginx/vite.config.js`에서 확인한다. Vite의 /api 대상은 현재 localhost:8080이다. HTTP_PORT를 바꾸면 개발 프록시와 테스트 주소도 확인한다.
- 브라우저는 상대 경로를 사용한다. 컨테이너끼리는 서비스명과 내부 포트를 사용한다. Compose의 edge에는 nginx, waf, security-api가 연결된다. app은 waf와 target-app, data는 두 API와 db를 연결한다.

## DB 초기화와 테이블 변경

PostgreSQL 컨테이너 하나에 두 DB가 있다. 초기화용 POSTGRES_USER의 기본값은 pjt4다. Compose는 각 API에 전용 DATABASE_URL을 전달한다.

- target-app은 target_user로 target_db에 연결한다. 모델은 users, posts, comments, files를 정의한다.
- security-api는 security_user로 security_db에 연결한다. 모델은 users, scan_runs, findings, deployments, exceptions, attack_logs, blocked_ips, waf_settings를 정의한다.
- 두 DB의 users는 별도 테이블이다. 실제 컬럼과 제약조건은 각 서비스의 app/models.py와 migrations/versions를 확인한다. 테이블이 있어도 대응하는 HTTP API가 구현됐다고 가정하지 않는다.

db/init.sql은 빈 볼륨의 첫 실행에서 계정과 DB를 만든다. 두 API 컨테이너는 시작할 때 각각 alembic upgrade head를 실행한다. 기존 테이블 변경은 [마이그레이션 절차](DEVELOPMENT_GUIDE.md)를 따른다.

계정 분리 이전에 생성한 볼륨에는 새 계정이 없을 수 있다. 연결 실패 시 설정과 초기화 이력을 먼저 확인한다. 보존할 데이터가 있으면 백업과 이전 절차를 정한다. 볼륨 삭제는 저장 데이터를 지우므로 일반 재시작 절차에 포함하지 않는다.

## 점검 결과 수집

GitHub Actions의 ci.yml과 make_result.py가 서비스별 결과를 만들고 security-api/app/collector.py가 수집한다. GITHUB_REPOSITORY와 GITHUB_READ_TOKEN이 설정되면 최근 완료된 push 실행 최대 20건을 약 60초 간격으로 조회한다. 토큰이 없으면 수집을 생략하고 API는 계속 실행한다. [결과 형식](API_CONTRACT.md)을 참고한다.

## 로컬 실행

Windows PowerShell에서 저장소 루트로 이동한다. 기존 .env는 그대로 둔다. 초기화 계정용 POSTGRES_PASSWORD와 각 앱용 TARGET_DB_PASSWORD, SECURITY_DB_PASSWORD는 서로 다른 설정이다. 실제 값은 공유하지 않는다.

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

[연결 확인](INTEGRATION_TEST.md)을 마친 뒤 종료할 때는 `docker compose down`을 쓴다.
