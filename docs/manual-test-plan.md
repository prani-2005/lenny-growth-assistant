# Manual test plan

- [ ] Start with `docker compose up --build`; health reports PostgreSQL healthy.
- [ ] Open the UI and confirm Local · Ollama is visible.
- [ ] Ask about product-market fit; confirm answer and citations.
- [ ] Ask a follow-up; confirm session context remains.
- [ ] Ask an unrelated factual question; confirm insufficient-evidence response.
- [ ] Generate Markdown and HTML artifacts.
- [ ] Confirm HTML appears in the viewer and `<script>` cannot execute.
- [ ] Select Claude without a key; confirm a clear provider error.
- [ ] Restart containers; confirm conversation rows remain in PostgreSQL.
- [ ] Generate a Markdown Ship 30 artifact; confirm it is approximately 1,250 words and downloads as `.md`.
- [ ] Generate the HTML equivalent; confirm it renders, downloads, and contains no executable script/event handler.
- [ ] Open two browser sessions; confirm their questions and follow-ups remain independent.
- [ ] Add an Anthropic key, select Cloud · Claude, and confirm the status names `anthropic-agent`.
- [ ] Remove the key, recreate the backend, and confirm Cloud · Claude fails with a clear structured error.
- [ ] Run `scripts/verify-fresh-clone.ps1` against the public repository before submission.
