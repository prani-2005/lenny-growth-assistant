# 2–3 minute demo video script

Keep your camera enabled and share the application window.

## 0:00–0:25 — Problem and user

“Product and growth teams have hundreds of hours of expert conversations, but finding a trustworthy answer and turning it into reusable content is slow. I built the Lenny Growth Assistant to provide transcript-grounded answers, traceable evidence, and in-product artifacts without requiring users to understand prompts or model infrastructure.”

## 0:25–0:50 — Architecture and local model

Show the **Local · Ollama** selector.

“The frontend calls a FastAPI service. Sessions, messages, metadata, and transcript chunks are persisted in PostgreSQL. The mandatory demo runs locally with Ollama; an optional cloud path uses the official Claude Agent SDK. The provider is explicit, and there is no silent local-to-cloud fallback.”

## 0:50–1:25 — Grounded question and follow-up

Ask: **How can a leader build a high-performing growth team?**

Point to the answer and Adam Fishman evidence card. Then ask: **Summarize your previous answer in exactly three bullet points.** Explain that the follow-up uses persisted session context and preserves citations.

## 1:25–1:55 — Artifact

Click **Generate Markdown**, show the approximately 1,250-word structured essay, and download it. Switch to HTML and explain that generated HTML is sanitized server-side and rendered in an iframe with an empty sandbox.

## 1:55–2:20 — Trust and failure behavior

Ask: **What is today's weather in Chennai?** Show the insufficient-evidence response. Briefly show `/api/health` or `docker compose ps` and mention structured logs and tests.

## 2:20–2:45 — Trade-off

“For the evaluator dataset I store portable JSON embeddings and rank them in the application. This simplifies local setup. At full archive scale I would move to pgvector with an HNSW index. I also use bounded local synthesis for predictable latency on a 4 GB GPU, while keeping the Claude Agent SDK option for higher-quality cloud generation.”

End by showing `20 passed` in the terminal.
