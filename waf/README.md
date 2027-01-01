# WAF

이 서비스는 보호 대상 API 앞에서 요청을 검사하고, 의심스러운 요청을 차단하는 웹 애플리케이션 방화벽입니다.

## 주요 기능

- SQL Injection 탐지 및 차단
- XSS 탐지 및 차단
- `.env`, `.git` 등 민감 경로 접근 차단
- Query String, 요청 본문, 사용자 입력 가능 헤더의 공격 패턴 검사
- 환경변수에 등록된 IP 차단
- IP별 단기간 과도한 요청 차단(Rate Limit)
- 차단 결과를 `security-api`에 보안 이벤트로 전송
- 정상 요청을 `target-app`으로 전달

## 환경변수

```env
UPSTREAM_URL=http://target-app:8000
SECURITY_API_URL=http://security-api:8000
WAF_EVENT_TOKEN=change-me
WAF_RATE_LIMIT=60
WAF_RATE_WINDOW_SECONDS=60
WAF_BLOCKED_IPS=
```

`WAF_BLOCKED_IPS`는 쉼표로 구분합니다.

```env
WAF_BLOCKED_IPS=203.0.113.50,198.51.100.20
```

## 테스트

```powershell
pytest -q
```

IP 차단과 Rate Limit 테스트는 테스트 실행 중에만 차단 목록과 요청 제한을 임시로 설정합니다.
