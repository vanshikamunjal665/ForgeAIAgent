#!/usr/bin/env bash
set -euo pipefail

export OLLAMA_HOST="${OLLAMA_HOST:-0.0.0.0:11434}"
export OLLAMA_MODELS="${OLLAMA_MODELS:-/app/.ollama/models}"
export OLLAMA_NO_CLOUD="${OLLAMA_NO_CLOUD:-1}"
export FORGEAI_BASE_URL="${FORGEAI_BASE_URL:-http://127.0.0.1:11434}"
export FORGEAI_MODEL="${FORGEAI_MODEL:-qwen3.5:4b}"
export PORT="${PORT:-7860}"

mkdir -p "$OLLAMA_MODELS"

# Hugging Face persistent storage is only available at runtime.
if [ -d /data ] && [ -w /data ]; then
  export FORGEAI_RUNS_DIR="${FORGEAI_RUNS_DIR:-/data/runs}"
  mkdir -p "$FORGEAI_RUNS_DIR"
fi

echo "Starting local Ollama on $OLLAMA_HOST"
ollama serve >/app/ollama.log 2>&1 &

for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! ollama show "$FORGEAI_MODEL" >/dev/null 2>&1; then
  echo "Pulling $FORGEAI_MODEL (first boot only when storage is attached)"
  ollama pull "$FORGEAI_MODEL"
fi

echo "Starting ForgeAI on port $PORT"
exec uvicorn api.app:app --host 0.0.0.0 --port "$PORT"
