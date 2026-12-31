import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.collector import collect_forever
from app.errors import register_error_handlers
from app.routers import scan_runs
from app.database import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 서버가 떠 있는 동안 GitHub Actions 결과를 주기적으로 가져온다
    task = asyncio.create_task(collect_forever())
    yield
    task.cancel()


app = FastAPI(title="보안관리 API", lifespan=lifespan)
router = APIRouter(prefix="/api/admin")


@app.get("/health")
def health():
    """컨테이너 상태 확인용"""
    return {"service": "security-api", "status": "ok", "git_sha": os.getenv("GIT_SHA", "local")}


@router.get("/status")
def status(db: Session = Depends(get_db)):
    """화면 -> Nginx -> API -> DB 연결 확인용"""
    db_name = db.execute(text("SELECT current_database()")).scalar_one()
    return {
        "service": "security-api",
        "database": db_name,
        "git_sha": os.getenv("GIT_SHA", "local"),
    }


app.include_router(router)
app.include_router(scan_runs.router)
register_error_handlers(app)
