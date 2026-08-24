# PRD — The Lenny Growth Assistant

## Discovery brief

**Primary user:** product managers, founders, and growth operators who need actionable expert guidance without manually searching long podcast transcripts.

**Job to be done:** ask a complex product or growth question, understand the supporting evidence, continue the discussion, and transform the result into a reusable document.

**Problem removed:** slow manual discovery, untraceable generic AI answers, prompt-writing overhead, and copy/paste between research and writing tools.

## Success metrics

1. 90% of supported evaluation questions return a relevant answer with at least one valid source.
2. 100% of unsupported benchmark questions receive an explicit insufficient-evidence response.
3. A fresh evaluator reaches the first useful answer in under ten minutes after cloning.

## Assumptions

- This is an internal research assistant, not a source of professional advice.
- The transcript archive may be used for evaluation and educational purposes subject to its repository notice.
- A curated subset is sufficient for the MVP; the ingestion pipeline supports additional Markdown transcripts.
- Provider switching is session-level and never silently falls back from local to cloud.

## Scope

| Included | Intentionally excluded |
|---|---|
| Grounded multi-turn chat | User accounts and organization RBAC |
| PostgreSQL session persistence | Full 269-episode production ingestion in the submitted ZIP |
| Local Ollama and Claude providers | Hybrid BM25 reranking |
| Markdown/HTML artifacts | Collaborative editing |
| Safe in-app artifact viewer | External publishing |
| Structured health and errors | Full observability vendor stack |

## Primary flow and acceptance criteria

1. User starts a session and sees the active provider.
2. User asks a question; the system retrieves chunks and returns citations.
3. A follow-up preserves session context.
4. Unsupported questions are rejected rather than guessed.
5. User generates a Ship 30 for 30 style Markdown or HTML artifact.
6. HTML is sanitized and rendered in a sandboxed iframe.

### Acceptance criteria

- Supported product/growth questions return a direct answer with at least one valid structured source.
- Follow-ups operate on the latest grounded answer in the same session and do not leak across sessions.
- Unsupported questions return the exact insufficient-evidence behavior.
- Ship 30 artifacts contain 1,100–1,400 words, a hook, headings, skimmable structure, citations, and a concrete takeaway.
- The Claude option uses the official Claude Agent SDK and fails clearly when its key is absent.
- Markdown downloads as `.md`; sanitized HTML downloads as `.html` and renders in an empty-sandbox iframe.
- A fresh clone can be built, health-checked, and tested from documented commands.

## Risks and mitigation

| Risk | Mitigation |
|---|---|
| Hallucination | Relevance threshold, evidence-only system instruction, source IDs |
| Local-model quality | Smaller context, explicit evidence, deterministic failure mode |
| Latency | Small top-k, local embeddings, bounded history |
| Data leakage | No silent cloud fallback; secrets only through environment |
| Unsafe HTML | Server sanitization plus iframe sandbox |
| Transcript rights | Demo fixtures are labeled paraphrases; users ingest authorized content |

## Implementation plan

Deliver a Docker Compose monorepo with a typed FastAPI contract, PostgreSQL models, ingestion and retrieval modules, provider adapters, a responsive two-pane UI, critical automated tests, and operational documentation.
