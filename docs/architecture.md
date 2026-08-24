# Architecture

## Component boundaries

```mermaid
flowchart LR
  UI[React chat and artifact UI] --> API[FastAPI]
  API --> DB[(PostgreSQL)]
  API --> R[Retriever]
  R --> DB
  API --> P[Provider adapter]
  P --> O[Ollama]
  P --> C[Claude Agent SDK]
```

The UI never calls a model directly. FastAPI owns validation, persistence, retrieval, provider selection, citation packaging, and artifact sanitization.

## Data model

- `sessions`: UUID, timestamps, metadata including selected provider.
- `messages`: session FK, role, content, sources JSON, provider used, timestamp.
- `transcript_chunks`: episode metadata, chunk text, embedding, chunk order.

The MVP stores embeddings as JSON to remain portable. Production migration: enable pgvector, change `embedding` to `vector(N)`, create an HNSW index, and replace application-side cosine ranking with an ordered SQL vector-distance query.

## API

- `POST /api/sessions`
- `POST /api/sessions/{id}/messages`
- `POST /api/artifacts/generate`
- `GET /api/health`

Validation failures use FastAPI's typed 422 response. Known provider and session failures use structured 4xx/503 details.

## Ingestion and retrieval

Markdown frontmatter is parsed for traceability. Text is split into overlapping chunks. Ollama `all-minilm` produces embeddings; a deterministic local feature-hash fallback keeps setup diagnosable before the embedding model is pulled. The same embedding method is used for the query. Results below the threshold are rejected.

## Agent routing

The standard route is retrieve → evidence prompt → answer. The optional cloud path is implemented with the official Claude Agent SDK using a one-turn evidence-only agent; shell, filesystem, and web tools are disallowed. The local Ollama path uses embeddings plus bounded grounded synthesis to remain responsive on the evaluator's 4 GB GPU.

Artifact requests cross a dedicated skill boundary in `skills/ship-30-for-30/SKILL.md` and `backend/app/ship30_skill.py`. The skill transforms the latest persisted grounded answer, targets 1,100–1,400 words, preserves citations, and emits either Markdown or semantic HTML. It does not perform unrelated retrieval or add uncited factual claims.

## Provider toggle

`LLM_PROVIDER` sets the default. Each session/request may choose `ollama` or `anthropic`. Both implement one generate contract. Provider failure returns 503; the system never silently sends local content to cloud.

## Artifact security

Generated HTML is untrusted. The backend allows only formatting, table, link, and structural tags; it strips scripts, event handlers, embedded objects, forms, and unsafe protocols. The frontend renders the sanitized result in an iframe with an empty sandbox permission set. This is defense in depth.

## Failure boundaries and observability

Request logs record route, status, and latency without prompt bodies or secrets. Retrieval logs record query length and returned chunk count. Ingestion logs record indexed chunk totals. Sanitization logs record removed character counts. Missing sessions return structured 404 errors; unavailable providers return structured 503 errors; empty retrieval returns the explicit insufficient-evidence response; database startup retries are bounded.

## Deployment topology

Docker Compose starts frontend, FastAPI, PostgreSQL, and Ollama. Persistent volumes retain database and model data. In production, place TLS and authentication at the ingress, use managed PostgreSQL with pgvector, run migrations during release, and export structured logs.
