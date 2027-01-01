# WAF 관련 파일별 역할

WAF 기능을 구성하는 파일과 각 파일의 담당 역할을 정리한 문서입니다.

| 파일 | 역할 |
|---|---|
| `waf/app/main.py` | WAF 요청 검사, 공격 차단, 정상 요청 전달, 보안 로그 전송 |
| `waf/app/detector.py` | SQL Injection, XSS, 민감 경로 등 공격 패턴 탐지 |
| `waf/tests/test_main.py` | 정상 요청, 공격 차단, IP 차단, Rate Limit 기능 테스트 |
| `security-api/app/main.py` | WAF가 보낸 공격 로그 수신 및 `security_db` 저장 |
| `security-api/tests/test_main.py` | 보안 로그 저장 API 테스트 |
| `docker-compose.yml` | WAF·security-api·target-app 연결 및 환경변수 설정 |
| `.env.example` | 프로젝트 실행에 필요한 환경변수 작성 예시 |
| `waf/README.md` | WAF 기능과 실행 방법 설명 |
| `docs/WAF_CONTRACT.md` | WAF와 security-api 간 API·응답·로그 전송 규격 설명 |

## 요청 처리 흐름

```text
사용자 요청
    ↓
waf/app/main.py
    ↓
waf/app/detector.py에서 공격 패턴 검사
    ↓
공격 요청이면 403 차단 및 security-api로 로그 전송
정상 요청이면 target-app으로 전달
```
