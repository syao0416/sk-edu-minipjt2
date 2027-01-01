# WAF 연동 규격

## 요청 흐름

- Nginx는 `/api/target` 경로의 보호 대상 요청을 `waf:8000`으로 전달합니다.
- WAF는 검사 결과가 정상인 요청을 `target-app:8000`으로 전달합니다.
- WAF는 차단된 요청의 보안 이벤트를 `security-api:8000/api/admin/attack-logs`로 전송합니다.

## 차단 응답

```json
{
  "code": "WAF_BLOCKED",
  "message": "의심스러운 요청이 차단되었습니다.",
  "rule": "SQL_INJECTION",
  "request_id": "uuid"
}
```

응답 상태 코드는 `403`입니다. 응답에는 다음 헤더가 포함됩니다.

- `X-Request-ID`: 요청 추적용 ID
- `X-WAF-Action: BLOCK`: WAF가 요청을 차단했다는 표시
- `X-Process-Time`: WAF의 요청 처리 시간

## 요청 검사 범위

WAF는 다음 요청 정보를 검사합니다.

- URL 경로
- Query String
- 요청 본문
- 사용자 입력 가능 HTTP 헤더(`Cookie`, `Authorization`, `Referer`, `User-Agent`, `X-*`)

검사 대상 헤더 자체를 차단하는 것은 아닙니다. 헤더 값에 SQL Injection이나 XSS와 같은 공격 패턴이 포함된 경우에만 요청을 차단합니다.

## 보안 이벤트 전송 형식

```json
{
  "occurred_at": "2026-12-31T14:30:00+09:00",
  "client_ip": "127.0.0.1",
  "method": "GET",
  "path": "/api/target/status",
  "attack_type": "SQL_INJECTION",
  "rule_id": "SQL_INJECTION",
  "matched": "SQL_INJECTION",
  "action": "blocked",
  "commit_sha": "local"
}
```

내부 로그 전송 요청에는 `WAF_EVENT_TOKEN`이 설정되어 있을 때 `X-WAF-Event-Token` 헤더를 포함합니다.

보안 이벤트 저장에 실패하더라도 원래 공격 요청을 허용해서는 안 됩니다. 로그 저장이 실패한 경우에도 WAF는 요청을 계속 `403`으로 차단해야 합니다.

## 실행 환경 설정

```env
UPSTREAM_URL=http://target-app:8000
SECURITY_API_URL=http://security-api:8000
WAF_EVENT_TOKEN=change-me
WAF_RATE_LIMIT=60
WAF_RATE_WINDOW_SECONDS=60
WAF_BLOCKED_IPS=
```
