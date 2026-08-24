#!/usr/bin/env sh
set -eu
source_path="$(pwd)/data/lennys-source"
if [ -d "$source_path/.git" ]; then
  git -C "$source_path" pull --ff-only
else
  git clone --depth 1 https://github.com/ChatPRD/lennys-podcast-transcripts.git "$source_path"
fi
python3 -m pip install PyYAML==6.0.2
python3 scripts/import_transcripts.py data/lennys-source --limit 8 --replace
docker compose build backend
docker compose exec postgres psql -U lenny -d lenny -c "TRUNCATE TABLE transcript_chunks;"
docker compose up -d --force-recreate backend
echo "Waiting for the eight transcripts to be embedded and indexed..."
docker compose logs -f backend
