import os

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

app = FastAPI(title="보호 대상 앱")
router = APIRouter(prefix="/api/target")


@app.get("/health")
def health():
    """컨테이너 상태 확인용"""
    return {"service": "target-app", "status": "ok", "git_sha": os.getenv("GIT_SHA", "local")}


@router.get("/status")
def status(db: Session = Depends(get_db)):
    """화면 -> Nginx -> API -> DB 연결 확인용"""
    db_name = db.execute(text("SELECT current_database()")).scalar_one()
    return {
        "service": "target-app",
        "database": db_name,
        "git_sha": os.getenv("GIT_SHA", "local"),
    }


app.include_router(router)
