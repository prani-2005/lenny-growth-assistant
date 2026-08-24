# Coding-agent work log

## Successful decisions

- Chose one database service and a portable embedding representation for a reproducible evaluator setup.
- Added deterministic demo behavior so the UI can be evaluated before large Ollama model downloads finish.
- Kept citations as structured API data rather than parsing links from prose.
- Applied backend sanitization and iframe sandboxing as separate controls.

## Failed attempts and corrections

- Initial design considered a separate vector service; replaced it with PostgreSQL-backed chunks to reduce operational burden.
- Initial embedding description implied Anthropic embeddings; corrected to Ollama `all-minilm` with a local fallback.
- Avoided silent local-to-cloud fallback because it would create privacy and cost surprises.

No secrets or private prompt data are included in this log.
