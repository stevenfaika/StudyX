# StudyX backend — FastAPI + async SQLAlchemy + SQLite.
# Build from the backend directory:  docker build -t studyx-api .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Honour the platform-provided PORT (Render, Fly.io); fall back to 8000 locally.
CMD uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
