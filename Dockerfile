# Single-container deployment for Hugging Face Spaces (sdk: docker, app_port: 7860).
# It serves the React build, the FastAPI boundary, and the optional Gradio UI,
# with Ollama running in the same container.

FROM node:24-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/app \
    PORT=7860 \
    OLLAMA_HOST=0.0.0.0:11434 \
    OLLAMA_MODELS=/app/.ollama/models \
    OLLAMA_NO_CLOUD=1 \
    FORGEAI_BASE_URL=http://127.0.0.1:11434 \
    FORGEAI_MODEL=qwen3.5:4b

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates curl zstd \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://ollama.com/install.sh | sh

COPY requirements.txt ./
RUN pip install -r requirements.txt

RUN useradd -m -u 1000 user \
    && mkdir -p /app/.ollama/models /app/runs \
    && chown -R user:user /app

WORKDIR /app
COPY --chown=user:user --from=frontend /app/frontend/dist ./frontend/dist
COPY --chown=user:user . .
RUN chmod +x scripts/start_space.sh

USER user
EXPOSE 7860 11434
HEALTHCHECK --interval=30s --timeout=10s --start-period=600s --retries=3 \
    CMD curl -fsS http://127.0.0.1:7860/api/health || exit 1

ENTRYPOINT ["bash", "scripts/start_space.sh"]
