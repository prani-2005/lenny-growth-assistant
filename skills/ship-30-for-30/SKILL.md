# Ship 30 for 30 grounded essay skill

## Trigger

Use this skill when the user asks to turn the latest grounded answer into an essay, article, long-form post, or Ship 30 for 30 artifact.

## Preconditions

- A previous assistant answer must contain meaningful transcript-grounded claims.
- At least one structured source must be attached to that answer.
- The skill transforms existing evidence; it does not run a new unrelated retrieval.

## Writing contract

- Target approximately 1,250 words; accept 1,100–1,400 words.
- Open with a concrete tension or surprising distinction.
- Develop one central idea through short sections.
- Use descriptive headings, selective bullets, and limited bold emphasis.
- End with a specific action the reader can take.
- Preserve `[n]` citations on transcript-grounded claims.
- Never invent guests, episodes, quotations, metrics, or customer examples.
- Prefer an explicit limitation over unsupported specificity.

## Output contract

- Markdown is directly downloadable as `.md`.
- HTML contains semantic headings, paragraphs, lists, and links only.
- HTML is sanitized server-side and rendered in a sandboxed iframe.
