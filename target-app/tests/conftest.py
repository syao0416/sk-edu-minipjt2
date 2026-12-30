import os

# 단위 테스트는 실제 DB에 접속하지 않는다
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
