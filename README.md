# 형상관리 연계형 웹 애플리케이션 통합 보안관리 시스템

배포 전 취약점 점검, 배포 통제, 배포 후 WAF 관제를 커밋 하나를 기준으로 추적하는 시스템입니다.

## 실행

Docker Desktop을 켠 뒤 실행합니다.

```
docker compose up -d --build
docker compose ps
```

- 보호 대상 앱: http://localhost:8080/target
- 보안관리: http://localhost:8080/admin

두 화면에 모두 "연결 성공"이 나오면 정상입니다. 포트나 DB 비밀번호를 바꾸려면 `.env.example`을 `.env`로 복사해서 수정합니다. DB 비밀번호는 첫 실행 때 정해지므로, 이미 실행했다면 `docker compose down -v`로 DB를 지우고 다시 시작해야 합니다. 이때 저장된 데이터도 모두 삭제됩니다.

## 구성

| 폴더 | 컨테이너 | 역할 |
|---|---|---|
| `nginx` | nginx | React 화면, 요청 분배 (외부 포트는 여기만 엶) |
| `waf` | waf | 보호 대상 앱으로 가는 요청 검사와 전달 |
| `security-api` | security-api | 점검 결과, 배포 이력, 관제 |
| `target-app` | target-app | 보호 대상 샘플 앱 |
| `db` | db | PostgreSQL (`security_db`, `target_db`) |

DB 계정

| 계정 | 쓰는 곳 | 접속할 수 있는 DB |
|---|---|---|
| `pjt4` | 초기화, 직접 점검 (관리자) | 전체 |
| `target_user` | target-app | `target_db`만 (Owner) |
| `security_user` | security-api | `security_db`만 (Owner) |

계정은 DB를 처음 만들 때만 생성됩니다. 계정 분리 전에 실행한 적이 있으면 `docker compose down -v` 후 다시 실행합니다. 저장된 데이터는 모두 삭제됩니다.

요청 경로

- `/api/target` : nginx → waf → target-app
- `/api/admin` : nginx → security-api

## 테이블 변경

테이블은 각 서비스의 `app/models.py`에 정의하고, 변경 이력은 Alembic으로 관리합니다. 컨테이너가 시작될 때 최신 구조가 자동으로 적용됩니다.

`models.py`를 수정한 뒤 최상위 폴더의 PowerShell에서 마이그레이션 파일을 만듭니다. 보안관리 테이블이면 `target-app` 두 곳을 모두 `security-api`로 바꿉니다.

```
docker compose build target-app
docker compose run --rm --user root -v "${PWD}/target-app:/code" target-app alembic upgrade head
docker compose run --rm --user root -v "${PWD}/target-app:/code" target-app alembic revision --autogenerate -m "create posts"
docker compose up -d --build
```

`migrations/versions`에 생긴 파일을 열어 내용을 확인하고 `models.py`와 함께 커밋합니다.

## 테스트

API 폴더(`waf`, `security-api`, `target-app`)에서 각각 실행합니다.

```
pip install -r requirements-dev.txt
pytest
```

화면은 `nginx` 폴더에서 실행합니다.

```
npm ci
npm test
```

## GitHub Actions

테스트와 보안 점검(Bandit, pip-audit)을 모두 통과하면 이미지를 빌드하고, `main`에 push한 경우에만 Docker Hub에 올립니다. 태그는 커밋 SHA와 `latest`입니다.

저장소의 Settings → Secrets and variables → Actions에 두 값을 먼저 등록해야 합니다.

- Variables: `DOCKERHUB_USERNAME`
- Secrets: `DOCKERHUB_TOKEN` (Docker Hub에서 Read & Write 권한으로 발급)

올라간 이미지로 실행하려면 `.env`에 `DOCKERHUB_USERNAME`과 `IMAGE_TAG`를 넣고 실행합니다.

```
docker compose pull
docker compose up -d --no-build
```
