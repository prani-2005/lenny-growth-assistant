$ErrorActionPreference = "Stop"
if(-not (Test-Path ".env")){Copy-Item ".env.example" ".env"}
docker compose up -d postgres ollama
docker compose exec ollama ollama pull all-minilm
docker compose exec ollama ollama pull qwen2.5:3b
docker compose up -d --build backend frontend
Write-Host "Lenny Growth Assistant is ready at http://localhost:3000" -ForegroundColor Green
