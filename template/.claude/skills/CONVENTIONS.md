# Repository conventions for the skills

The places of things in this repository, for every skill that reads or writes
them. `CLAUDE.md` holds the ground rules; this file maps the skills' terms
onto them.

- **The spec is human-maintained.** `spec/chapters/` holds the owner's
  concept. Agents correct language and markup, draw diagrams and keep IDs and
  links consistent. They write content only when the owner has stated or
  confirmed it in the session, and otherwise propose it.
- **Glossary**: `spec/chapters/glossary.rst`, a Sphinx `.. glossary::` list
  (term, then an indented one- or two-sentence definition). Domain terms
  only, no implementation details.
- **Decisions (ADRs)**: `.. dec::` needs in `spec/chapters/decisions.rst`,
  `:id: DEC-<NAME>` (a few uppercase words saying what was decided, never reused), `:status:` proposed,
  accepted or superseded, `:affects:` the REQs or UCs. Body: **Context**,
  **Decision**, **Alternatives**, **Consequences**. A decision the owner has
  not explicitly accepted is `proposed`.
- **Use cases and requirements**: `.. uc::` (`UC-<NAME>`) in `use_cases.rst`,
  `.. req::` (`REQ-<AREA>-<NAME>`, `:satisfies:`, `:rationale:`,
  `:verification:`) in `requirements.rst`. The vocabulary of tickets, tests
  and code follows the glossary and these IDs.
- **Tests**: Bazel test targets in the project's packages, public in
  `project.bzl` so `bazel test //:ci` runs them. A test that verifies a requirement gets a `.. test::`
  need (`TEST-<NAME>`, `:verifies:` the REQ IDs) in the spec;
  `bazel test //:traceability` lists requirements still without one.
- **Checks**: `bazel test //:ci` is the whole CI (every public target
  builds, every public test passes), locally and on GitHub. There is no
  separate lint or typecheck command: they are Bazel tests, and a new check
  joins CI by being a public test in `project.bzl`.
- **Coding standards**: the ground rules in `CLAUDE.md` (hermetic builds,
  generic changes go to the template, public and private targets) and the
  conventions of the "Repository" chapter (`spec/repository/`).
- **Issue tracker**: GitHub issues of this repository, through `gh`
  (`gh issue create|view|list|edit`). Reference requirements by ID in issue
  bodies. Label agent-ready issues `ready-for-agent`; create the label first if it
  is missing (`gh label create ready-for-agent --color 0e8a16 --description
  "Ready for an AI agent to implement"`).
- **Notes and research**: `docs/research/<topic>.md`, created on first use.
- **Throwaway work** (prototypes, handoffs): a branch named
  `prototype/<topic>`, or the system temp directory; never `main`.
