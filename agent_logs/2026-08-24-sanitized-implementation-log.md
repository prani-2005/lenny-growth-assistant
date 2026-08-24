# Sanitized coding-agent implementation log

This is a chronological, secret-free engineering log. It is a concise export rather than a verbatim private reasoning trace. No API keys, credentials, private repository tokens, or sensitive prompt data are included.

## Discovery and scope

- Converted the brief into four user-visible capabilities: grounded chat, contextual follow-ups, Ship 30 transformation, and safe artifacts.
- Selected FastAPI, PostgreSQL, Ollama, and a React/Vinext interface.
- Chose a portable JSON embedding column for the evaluator-scale dataset and documented pgvector/HNSW as the production migration.

## Failure: frontend configuration did not start

- Symptom: Vite could not resolve `.openai/hosting.json`; a subsequent Windows-created JSON file contained a BOM and failed parsing.
- Correction: included a valid UTF-8 hosting manifest in the repository and changed the Compose frontend command to the supported Next/Vinext development entrypoint.

## Failure: optional native dependency missing

- Symptom: Cloudflare `workerd` binary returned `ENOENT` inside the Alpine frontend container.
- Correction: removed the incompatible path from the local development flow and used the stable Next/Vinext command on port 3000.

## Failure: sanitizer test dependency

- Symptom: test collection failed because Bleach's CSS sanitizer required `tinycss2`.
- Correction: pinned `tinycss2` in backend requirements and added an executable-script sanitizer regression test.

## Failure: environment variables collapsed into one line

- Symptom: Compose exposed `LLM_PROVIDER=ollamaOLLAMA_MODEL=...` and Ollama settings were empty.
- Correction: restored newline-separated `.env.example` values, added typed configuration, and documented container-level verification commands.

## Failure: slow local generation and browser timeouts

- Symptom: a 3B model running largely on CPU took 90–398 seconds, causing frontend fetch failures.
- Correction: bounded local inference, separated chat/artifact loading states, introduced deterministic grounded local synthesis, and retained the official Claude Agent SDK for optional cloud quality.

## Failure: irrelevant PMF retrieval

- Symptom: “PMF” matched “people, mission, and financials” from a recruiting discussion.
- Correction: expanded product-market-fit query aliases, added a disambiguation penalty, prioritized episode-title matches during curated import, and added regression coverage.

## Failure: duplicated and malformed citations

- Symptom: multiple chunks from one episode rendered as duplicate evidence cards; follow-up Markdown produced orphan list markers.
- Correction: consolidated sources by URL/title, compacted citation indexes, preserved citations inside deterministic list transformations, and added formatting tests.

## Completion pass

- Added official Claude Agent SDK routing with tools disabled for the evidence-only agent.
- Added a dedicated Ship 30 skill with a tested 1,100–1,400 word contract.
- Added live Compose/PostgreSQL tests for API persistence, session isolation, artifact generation, and structured errors.
- Added fresh-clone verification, traceability matrix, manual test plan, and camera-enabled demo script.
