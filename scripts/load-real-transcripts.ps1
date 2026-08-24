$ErrorActionPreference = "Stop"
$source = Join-Path $PWD "data\lennys-source"
if (Test-Path (Join-Path $source ".git")) {
    git -C $source pull --ff-only
} else {
    git clone --depth 1 https://github.com/ChatPRD/lennys-podcast-transcripts.git $source
}
python -m pip install PyYAML==6.0.2
python ".\scripts\import_transcripts.py" ".\data\lennys-source" --limit 8 --replace
docker compose build backend
docker compose exec postgres psql -U lenny -d lenny -c "TRUNCATE TABLE transcript_chunks;"
docker compose up -d --force-recreate backend
Write-Host "Waiting for the eight transcripts to be embedded and indexed..."
docker compose logs -f backend
