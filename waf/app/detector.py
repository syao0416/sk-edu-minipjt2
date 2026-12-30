def inspect(
    method: str, raw_path: bytes, query: bytes, headers: dict[str, str], body: bytes
) -> str | None:
    """공격이면 공격 유형을, 정상 요청이면 None을 돌려준다.

    TODO: SQL Injection, XSS, 경로 조작 규칙 추가. 지금은 모든 요청을 통과시킨다.
    """
    return None
