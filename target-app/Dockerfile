FROM python:3.13-slim

WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app

# 어떤 커밋으로 만든 이미지인지 기록 (GitHub Actions가 넣어 줌)
ARG GIT_SHA=local
ENV GIT_SHA=$GIT_SHA PYTHONUNBUFFERED=1

RUN useradd --no-create-home appuser
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
# 테이블을 최신 구조로 맞춘 뒤 서버를 시작한다
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
