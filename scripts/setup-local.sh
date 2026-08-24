#!/usr/bin/env sh
set -eu
test -f .env || cp .env.example .env
docker compose up -d postgres ollama
docker compose exec ollama ollama pull all-minilm
docker compose exec ollama ollama pull qwen2.5:3b
docker compose up -d --build backend frontend
echo "Open http://localhost:3000"
