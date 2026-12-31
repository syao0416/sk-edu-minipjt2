from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (테이블 정의를 Base에 등록하기 위해 필요)
from app.database import Base, engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)

# 접속 주소는 app/database.py와 같이 DATABASE_URL 환경변수를 쓴다
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
