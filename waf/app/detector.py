import re
from urllib.parse import unquote_plus


SQL_INJECTION = re.compile(
    r"""
    (
        union\s+select
        |select\s+.+\s+from
        |or\s+1\s*=\s*1
        |and\s+1\s*=\s*1
        |drop\s+table
        |insert\s+into
        |delete\s+from
        |-- 
        |/\*
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

XSS = re.compile(
    r"""
    (
        <\s*script
        |javascript\s*:
        |onerror\s*=
        |onload\s*=
        |<\s*iframe
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

SENSITIVE_PATH = re.compile(
    r"(^|/)(\.env|\.git|wp-admin|admin/config)(/|$)",
    re.IGNORECASE,
)


def inspect(
    method: str,
    raw_path: bytes,
    query: bytes,
    headers: dict[str, str],
    body: bytes,
) -> str | None:
    """
    요청을 검사하고 탐지된 규칙명을 반환합니다.
    정상 요청이면 None을 반환합니다.
    """

    path = unquote_plus(raw_path.decode("utf-8", errors="ignore"))
    query_text = unquote_plus(query.decode("utf-8", errors="ignore"))
    body_text = unquote_plus(body.decode("utf-8", errors="ignore"))

    # Accept, Connection 같은 표준 헤더에는 `*/*`처럼 공격 패턴과 우연히
    # 겹치는 값이 들어갈 수 있으므로, 사용자 입력 가능성이 높은 헤더만 검사한다.
    inspected_headers = {
        name: value
        for name, value in headers.items()
        if name.lower() in {"cookie", "authorization", "referer", "user-agent"}
        or name.lower().startswith("x-")
    }
    header_text = "\n".join(
        f"{name}: {value}" for name, value in inspected_headers.items()
    )
    request_text = f"{path}?{query_text}\n{header_text}\n{body_text}"

    if SENSITIVE_PATH.search(path):
        return "SENSITIVE_PATH"

    if SQL_INJECTION.search(request_text):
        return "SQL_INJECTION"

    if XSS.search(request_text):
        return "XSS"

    return None
