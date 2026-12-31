import os
import time
from contextlib import asynccontextmanager

import uuid

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from app.detector import inspect

UPSTREAM_URL = os.getenv("UPSTREAM_URL", "http://localhost:8000")

# 연결 구간마다 새로 정해지는 헤더라 그대로 전달하면 안 된다
SKIP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
    "content-encoding",
    "accept-encoding",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(base_url=UPSTREAM_URL, timeout=10) as client:
        app.state.client = client
        yield


# 문서 경로를 끄지 않으면 /docs 요청이 보호 대상 앱으로 전달되지 않는다
app = FastAPI(title="WAF", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
def health():
    return {"service": "waf", "status": "ok", "git_sha": os.getenv("GIT_SHA", "local")}


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
async def proxy(request: Request, path: str):
    started_at = time.perf_counter()
    body = await request.body()
    # 공격자가 보낸 인코딩을 그대로 보존하기 위해 원본 경로를 쓴다
    raw_path = request.scope["raw_path"]
    query = request.scope["query_string"]

    attack = inspect(request.method, raw_path, query, dict(request.headers), body)
    if attack:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        return JSONResponse(
            {
                "code": "WAF_BLOCKED",
                "message": "의심스러운 요청이 차단되었습니다.",
                "rule": attack,
                "request_id": request_id,
            },
            status_code=403,
            headers={
                "X-Request-ID": request_id,
                "X-WAF-Action": "BLOCK",
                "X-Process-Time": f"{(time.perf_counter() - started_at) * 1000:.2f}ms",
            },
        )

    target = raw_path + b"?" + query if query else raw_path
    upstream_request = request.app.state.client.build_request(
        request.method,
        httpx.URL(UPSTREAM_URL).copy_with(raw_path=target),
        headers=[(k, v) for k, v in request.headers.items() if k not in SKIP_HEADERS],
        content=body,
    )
    try:
        upstream = await request.app.state.client.send(upstream_request)
    except httpx.TimeoutException:
        return JSONResponse({"detail": "보호 대상 앱 응답 시간 초과"}, status_code=504)
    except httpx.RequestError:
        return JSONResponse({"detail": "보호 대상 앱에 연결할 수 없습니다"}, status_code=502)

    response = Response(content=upstream.content, status_code=upstream.status_code)
    for key, value in upstream.headers.multi_items():
        if key.lower() not in SKIP_HEADERS:
            response.headers.append(key, value)
    response.headers["X-WAF-Action"] = "ALLOW"
    response.headers["X-Process-Time"] = f"{(time.perf_counter() - started_at) * 1000:.2f}ms"
    return response
