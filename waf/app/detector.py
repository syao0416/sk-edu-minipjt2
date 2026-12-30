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

    request_text = f"{path}?{query_text}\n{body_text}"

    if SENSITIVE_PATH.search(path):
        return "SENSITIVE_PATH"

    if SQL_INJECTION.search(request_text):
        return "SQL_INJECTION"

    if XSS.search(request_text):
        return "XSS"

    return None
