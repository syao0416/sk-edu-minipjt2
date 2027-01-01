import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.collector import collect_forever
from app.database import get_db
from app.models import AttackLog


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 서버가 떠 있는 동안 GitHub Actions 결과를 주기적으로 가져온다
    task = asyncio.create_task(collect_forever())
    yield
    task.cancel()


app = FastAPI(title="보안관리 API", lifespan=lifespan)
router = APIRouter(prefix="/api/admin")


class AttackLogIn(BaseModel):
    occurred_at: datetime
    client_ip: str
    method: str
    path: str
    attack_type: str
    rule_id: str
    matched: str
    action: str = "blocked"
    commit_sha: str | None = None


@router.post("/attack-logs", status_code=201)
def create_attack_log(
    event: AttackLogIn,
    db: Session = Depends(get_db),
    token: str | None = Header(default=None, alias="X-WAF-Event-Token"),
):
    expected = os.getenv("WAF_EVENT_TOKEN", "")
    if expected and token != expected:
        raise HTTPException(status_code=401, detail="Invalid WAF event token")

    log = AttackLog(**event.model_dump())
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"saved": True, "attack_id": log.attack_id}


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
