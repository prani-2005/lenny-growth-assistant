# The Lenny Growth Assistant

A full-stack, source-grounded product and growth assistant for the Forward Deployed Engineer take-home. It combines multi-turn RAG, PostgreSQL persistence, a Claude Agent SDK cloud path, mandatory local Ollama inference, a dedicated Ship 30 for 30 content skill, and a secure in-app Artifact Viewer.

## What works

- Independent persisted chat sessions and typed FastAPI contracts
- Markdown/YAML transcript ingestion and traceable citations
- Local Ollama embeddings and chat generation
- Optional Claude Agent SDK cloud provider
- Evidence threshold and honest unsupported-question behavior
- Dedicated Ship 30 for 30 skill producing grounded 1,100–1,400 word essays (approximately 1,250 words)
- Independently generated Markdown and sanitized HTML artifacts with preview, copy, regenerate, and real `.md`/`.html` downloads
- Follow-up routing that summarizes or rewrites the latest grounded answer without losing its cited evidence
- Guarded generation that rejects citation-only model output and falls back to retrieved transcript sentences
- Responsive interface, structured logging, Compose startup, and tests

The included transcript files are **paraphrased test fixtures**, not verbatim podcast content. Extend them with authorized files from the [Lenny transcript archive](https://github.com/ChatPRD/lennys-podcast-transcripts).

## Architecture

```text
Browser → React/Vinext UI → FastAPI → PostgreSQL transcript/session store
                                ├── Ollama chat + embeddings (default)
                                └── Claude Agent SDK (optional cloud)
```

See `docs/architecture.md`, `docs/PRD.md`, and `docs/design.md` for the full handoff.

## Prerequisites

- Docker Desktop with at least 10 GB free disk
- 8 GB RAM minimum; 16 GB recommended for `qwen2.5:3b`
- Optional Anthropic API key for cloud inference

## Run on Windows PowerShell

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-windows.ps1
```

## Run on macOS/Linux

```bash
sh scripts/setup-local.sh
```

Open `http://localhost:3000`. API docs are at `http://localhost:8000/docs`; health is at `http://localhost:8000/api/health`.

`DEMO_MODE=false` is the submission default. A provider failure is visible instead of being hidden by a canned response. Verify the UI reports `ollama:qwen2.5:3b` before recording the demo.

## Configuration

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | Async PostgreSQL connection |
| `LLM_PROVIDER` | Yes | `ollama` or `anthropic` |
| `OLLAMA_BASE_URL` | Local | Ollama API URL |
| `OLLAMA_MODEL` | Local | Local chat model |
| `EMBEDDING_MODEL` | Local | Local embedding model |
| `ANTHROPIC_API_KEY` | Cloud only | Secret; never commit |
| `RETRIEVAL_TOP_K` | No | Maximum retrieved chunks |
| `RETRIEVAL_MIN_SCORE` | No | Unsupported-answer threshold |
| `DEMO_MODE` | No | Evaluator fallback before model pull |

## Add transcripts

Place Markdown in `data/transcripts/<episode>/transcript.md`:

```markdown
---
guest: Guest name
title: Episode title
youtube_url: https://youtube.com/...
publish_date: 2025-01-01
---
Transcript content...
```

Automatically clone the public educational archive, import eight transcripts, rebuild the index, and follow ingestion logs:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\load-real-transcripts.ps1
```

Press `Ctrl+C` after the log contains `ingest_complete`. This stops log-following only; the application continues running.

Alternatively, import up to 20 authorized transcripts from an existing clone:

```powershell
python scripts/import_transcripts.py C:\path\to\lennys-podcast-transcripts --limit 20
docker compose exec postgres psql -U lenny -d lenny -c "TRUNCATE TABLE transcript_chunks;"
docker compose restart backend
```

An empty transcript table is populated automatically on backend startup. Production should use an idempotent ingestion job keyed by content hash.

## Provider behavior

The provider is visible in the UI. Ollama and Claude implement one application contract. There is no silent local-to-cloud fallback: missing keys or an unavailable local model return a structured 503 when demo mode is disabled.

The cloud route uses the official `claude-agent-sdk` package. It runs a one-turn, evidence-only agent with filesystem, shell, and web tools explicitly disabled. The local route uses Ollama embeddings and a bounded deterministic grounded synthesis path so the mandatory demo remains responsive on a 4 GB laptop GPU. No session is silently moved from local to cloud.

To verify Claude after adding a key to `.env`:

```powershell
docker compose up -d --force-recreate backend
docker compose exec backend python -c "import claude_agent_sdk; print('Claude Agent SDK installed')"
```

Select **Cloud · Claude** in the UI and ask a supported product question. With no key, the API returns a structured provider error rather than exposing or guessing a secret.

## Ship 30 for 30 skill

The routing contract is documented in `skills/ship-30-for-30/SKILL.md` and implemented in `backend/app/ship30_skill.py`. It activates only after a grounded answer exists, preserves its structured sources, targets 1,100–1,400 words, includes a hook, narrative progression, skimmable headings and bullets, and closes with a specific action. Markdown and HTML use the same content contract; HTML is sanitized before it reaches the viewer.

## Tests

```bash
docker compose run --rm backend pytest -q backend/tests
npm ci
npm run build
```

The backend suite contains 20 tests, including live Compose/PostgreSQL integration coverage for API contracts, persistence, session isolation, artifact routing, structured errors, Claude Agent SDK routing, retrieval quality, citation behavior, essay length, and HTML safety. A passing run ends with `20 passed`.

The end-to-end checklist is `docs/manual-test-plan.md`.

## Troubleshooting

- **Ollama unavailable:** run `docker compose ps`, pull both models, and inspect `docker compose logs ollama`.
- **Database unavailable:** inspect `docker compose logs postgres backend`; backend startup retries automatically.
- **No sources:** verify transcript files, reset the development volume, and look for the `ingest_complete` log.
- **Port conflict:** stop the process using 3000, 8000, 5432, or 11434, or change its Compose host port.
- **Slow local responses:** enable GPU access with `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --force-recreate ollama backend`.
- **Claude unavailable:** add `ANTHROPIC_API_KEY` only to `.env`, then restart the backend.

## Security and handoff

- `.env` is ignored and `.env.example` contains safe placeholders.
- Generated HTML is sanitized server-side and displayed in a sandboxed iframe.
- Sources are returned from retrieval records, not trusted model-authored metadata.
- Logs exclude secrets.
- Sanitized implementation and failure logs are included in `agent_logs/`. If the evaluator requests verbatim transcripts, export them from the coding tool and redact credentials before committing.

## Deliverables map

| Deliverable | Location |
|---|---|
| Application | `app/`, `backend/` |
| PRD | `docs/PRD.md` |
| Architecture | `docs/architecture.md` |
| Design | `docs/design.md` |
| Tests | `backend/tests/`, `tests/`, `docs/manual-test-plan.md` |
| Agent logs | `agent_logs/` |
| Configuration | `.env.example`, `docker-compose.yml` |
| Traceability matrix | `docs/requirements-traceability.md` |
| Demo script | `docs/demo-video-script.md` |

## Fresh-clone release gate

After publishing the repository, run the clean-room verifier from outside the working copy:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify-fresh-clone.ps1 -RepoUrl "https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git"
```

It clones into an isolated temporary directory, creates `.env` from the safe example, builds Compose, checks health, runs the backend tests, and cleans up its own containers and temporary directory.

## Known MVP trade-off

Embeddings are stored as portable JSON and cosine-ranked in the application for the small evaluator dataset. For the complete archive, migrate the column to pgvector, add an HNSW index, and rank inside PostgreSQL. This keeps the supplied build reproducible while documenting the production path honestly.
