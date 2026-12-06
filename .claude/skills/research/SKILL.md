---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a cited Markdown note. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, citing each claim's source, under `docs/research/<topic>.md`.
3. Return a summary of five lines or fewer, with the file's path. Findings that should change the spec are proposals for the owner, not edits.
