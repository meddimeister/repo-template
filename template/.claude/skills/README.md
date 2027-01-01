# Agent skills

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) at
commit `3e16bfae7f8810fc16e49adce5e7fe0773c79762` (MIT, see
`LICENSE-mattpocock-skills`). The `pr` skill carries content from Dex
Horthy's `show-me` skill (see `pr/CREDITS.md`).

Adjusted to this repository: the glossary and decisions live in the spec,
tests run through Bazel and are traced to requirements, GitHub is the issue
tracker, and the spec is human-maintained. `CONVENTIONS.md` holds these
mappings for all skills. `code-review` is named `review` here, apart from
Claude Code's built-in `/code-review`. `ui-work` and `ui-review` are this
template's own, not from upstream; `ui-work/CREDITS.md` names the sources
their standards are distilled from.

These files belong to the template: change them there. To take a newer
upstream version, diff upstream between the recorded commit and the new one,
apply what still fits, and update the commit above.

| Skill                | Invoked by | Purpose                                                       |
| -------------------- | ---------- | ------------------------------------------------------------- |
| `grill-me`           | user       | Interview about a plan until every decision is settled        |
| `grill-with-docs`    | user       | The same, writing settled terms and decisions into the spec   |
| `to-tickets`         | user       | Break a plan into tracer-bullet GitHub issues with blockers   |
| `implement`          | user       | Build an issue or plan test-first, then review and commit     |
| `handoff`            | user       | Compact the session into a handoff document                   |
| `retro`              | user       | Suggest improvements to the agent environment after a session |
| `grilling`           | model      | The interview primitive behind the grill skills               |
| `domain-modeling`    | model      | Sharpen terms and decisions against the spec                  |
| `prototype`          | model      | Throwaway code that answers one design question               |
| `ui-work`            | model      | UI changes shown as screenshots: before, proposals, after     |
| `ui-review`          | model      | Audit of an existing UI: ranked findings, nothing changed     |
| `research`           | model      | Research primary sources into a cited note                    |
| `tdd`                | model      | Red-green loop at agreed seams, tests as Bazel targets        |
| `codebase-design`    | model      | Vocabulary for deep modules, seams and interfaces             |
| `diagnosing-bugs`    | model      | Feedback-loop-first diagnosis of hard bugs                    |
| `review`             | model      | Two-axis review of a change: standards and spec               |
| `pr`                 | model      | Shape of a pull request body or a larger commit message       |
| `writing-for-agents` | model      | Writing skills and CLAUDE.md                                  |
