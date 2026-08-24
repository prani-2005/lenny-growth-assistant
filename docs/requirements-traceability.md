# Assignment requirements traceability

| Requirement | Implementation | Verification |
|---|---|---|
| FastAPI API | `backend/app/main.py`, `schemas.py` | OpenAPI `/docs`, integration tests |
| Claude Agent SDK | `backend/app/llm.py`, `claude-agent-sdk` dependency | mocked SDK routing test + manual keyed test |
| Independent sessions | PostgreSQL `sessions` and `messages` | session-isolation integration test |
| Persistence | SQLAlchemy + PostgreSQL Compose service | persistence integration test + restart test |
| Local Ollama demo | Ollama chat/embedding adapter and visible UI toggle | health, model list, manual query |
| Cloud provider | Claude Agent SDK adapter | missing-key and keyed manual tests |
| Transcript ingestion | importer, overlapping chunker, startup indexing | chunk/retrieval tests and ingestion logs |
| Grounding | structured sources, citation compaction, threshold | quality tests and source cards |
| Follow-ups | persisted latest-grounded-answer routing | exact-bullet and session tests |
| Unsupported questions | retrieval/subject guard | manual weather test |
| Ship 30 skill | `skills/ship-30-for-30/`, `ship30_skill.py` | length/structure test |
| Markdown/HTML artifacts | artifact endpoint and viewer | integration and manual download tests |
| HTML security | Bleach CSS sanitization + empty iframe sandbox | sanitizer test and manual script test |
| One-command stack | `docker-compose.yml` | fresh-clone verifier |
| Configuration | `.env.example`, typed settings | README and missing-key test |
| Observability | structured request/retrieval/ingestion/sanitizer logs | Compose logs |
| Handoff documents | README, PRD, design, architecture, manual plan | repository review |
| Agent logs | `agent_logs/` | redaction review |
| Demo video | `docs/demo-video-script.md` | candidate records and uploads video |
