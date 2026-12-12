FROM node:20-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


FROM python:3.12.11-slim AS backend

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/root/.cache/huggingface \
    DATABASE_URL=sqlite+aiosqlite:////data/preppilot.db \
    CHROMA_PERSIST_PATH=/data/chroma_db

COPY backend/requirements.txt ./requirements.txt

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --upgrade pip && \
    pip install -r requirements.txt

RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device='cpu')"

COPY backend/app ./app

COPY backend/preppilot.db ./seed/preppilot.db
COPY backend/chroma_db ./seed/chroma_db

COPY --from=frontend-build /app/frontend/dist ./frontend/dist

EXPOSE 8080

CMD ["sh", "-c", "mkdir -p /data && if [ ! -f /data/preppilot.db ]; then cp /app/seed/preppilot.db /data/preppilot.db; fi && if [ ! -f /data/chroma_db/chroma.sqlite3 ]; then mkdir -p /data/chroma_db && cp -a /app/seed/chroma_db/. /data/chroma_db/; fi && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
