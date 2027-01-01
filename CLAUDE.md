# repo-template

Copier template for new idea repos: hermetic Bazel build, Sphinx/PlantUML specification, dev container and CI that also runs locally.

This file tells AI assistants (and humans) how this repository works. Read the
ground rules first; they apply to every change. The "Repository" chapter of
the spec (`spec/repository/`) is the reference for everything else: folder
structure, build, specification, CI, dev container and template lifecycle.

# Working with the owner

- **Report like to a manager: short, outcome first, details only on
  request.** One or two sentences on what is now true, then only the
  decisions and blockers that need the owner; about 100 words. No steps,
  commands, file names, test counts, versions or logs unless asked: details
  bury the information that matters. The output style
  `.claude/output-styles/owner.md` (set in `.claude/settings.json`) applies
  this to every reply.
- **Ask for decisions, look up facts.** Put each decision as a short question
  with your recommendation; never ask for something you can find out.
- **Spend tokens where they matter:** read only what the task needs (targeted
  searches, line ranges), keep command output short, and use subagents only
  for broad searches or where a skill calls for them.
- **Say it directly.** No text starts with a question word that asks nothing
  ("What the parser does", "How caching works", "Whether a user may sign
  in", "Why one target"): no heading, label, table header, comment, doc
  summary, commit message or sentence. Name the thing or state the fact:
  "The parser's task", "Caching", "True when a user may sign in", "Reasons
  for one target". A real question, with its question mark, is fine.
  `bazel test //:lint.wording` checks the files.

# Ground rules

## 1. All builds MUST be hermetic

Every build and test runs through Bazel and depends only on inputs that Bazel
fetches and pins itself. Concretely:

- **No host tools.** Actions never rely on programs from the host `PATH`
  (no `run_shell`, `genrule` or `sh_*`, no `use_default_shell_env`, no
  `--action_env` passthrough). Every tool is a
  Bazel target: pinned Python packages in `third_party/python/`, the
  rules_java remote JDK, jars and archives via `http_*` rules with a `sha256`.
- **Everything pinned.** New dependencies get an exact version and an
  integrity hash (Bazel module versions in `MODULE.bazel`, Python packages via
  the lock file in `third_party/python/`, prebuilt wheels only, downloads
  with `sha256`). Never "latest".
- **No network inside actions.** Downloads happen in repository rules or
  module extensions, never at build time (e.g. no tool fetching its own
  packages); the sandbox blocks the network.
- **Reproducible outputs.** No timestamps, absolute paths or random values in
  outputs; pin them (see `tools/sphinx/reproducible_pdf.py`). Only then can
  Bazel's cache reuse what is built from them.
- **CI is one Bazel target.** `bazel test //:ci` is the whole CI, locally
  and on GitHub; the workflow runs nothing else. A check that cannot be a
  hermetic Bazel test does not belong in CI.
- **Verify.** A change is done when `bazel test //:ci` passes;
  `bazel test //:hermeticity` checks this rule. If a tool cannot be made
  hermetic, stop and discuss it instead of working around this rule.

## 2. Generic changes belong in the template

This repo is the template itself: its generic files are rendered with
[copier](https://copier.readthedocs.io) from its own `template/` directory
(`.copier-answers.yml` records the version). Change `template/` first, then
sync the root with `bazel run //:copier -- update --defaults --vcs-ref HEAD`. Anything that is not
specific to this project, for example:

- build setup: `.bazelrc`, `.bazelversion`, `MODULE.bazel` toolchains
- Bazel rules and tools under `tools/`
- the Python toolchain and its dependencies
- spec tooling and layout: `spec/conf.py` settings, `spec/_typst/`, diagram
  styles, the chapter skeleton
- the dev container
- CI and checks: `.github/`, `tools/public/`, `tools/lint/`,
  `tools/hermeticity/`
- the "Repository" chapter of the spec: `spec/repository/`
- the agent skills: `.claude/skills/`
- this file

shall be **detected and proposed as a generic solution** for the template:

1. When a change (requested or your own) touches such a file, say so
   explicitly and explain what makes it generic.
2. Propose the generic version: free of project names and content,
   parameterized through copier answers where needed.
3. Ask before changing the template. Once the template has the change, bring
   it back here with `bazel run //:copier -- update` rather than
   diverging by hand.

Project-specific content (the spec's text and diagrams, the project name,
experiments, the project's own packages) stays in this repo; see "Extending
the build and CI".

## 3. Public targets live in the root BUILD.bazel

Everything a person or CI calls is a **public target**, declared with
`public()` and called as `//:<name>`: the template's in the root
`BUILD.bazel`, the project's in `project.bzl`. All other targets are
**private** and visible to the root package only: tools in `tools/<tool>/`,
pinned dependencies in `third_party/<lang>/`, the spec in `spec/`, the
project's code in its own packages. Workflows call public targets or
wildcards (`//...`). `bazel test //:docs.check` fails when the docs show
other public targets than the sources, or a `bazel build|test|run` command
that calls a private target. After adding a public target, run
`bazel run //:docs`.

## 4. Spec and code stay consistent

The spec describes what the code does; a change to one is checked against
the other. When code changes behavior that a requirement, decision, use case
or the Repository chapter describes, the spec changes with it: the agent
updates the generic Repository chapter itself and proposes wording for
`spec/chapters/` to the owner (see "Specification"). When the spec changes,
the code and its tests follow. A Claude Code hook
(`.claude/hooks/spec-sync.sh`) enforces the check: an agent that changed
code but not the spec is stopped once and must check the spec, or state that
it is not affected. `bazel test //:traceability` and `//:docs.check` keep
the links and the public targets consistent.

## 5. The build stays fast

A change runs only the steps it affects; everything else comes from the
cache, in every working copy. Speed never costs a check: make a check
reuse more, not test less. ("Speed" in `spec/repository/build.rst`.)

- **Narrow inputs.** A target reads the files it needs, never the whole
  repository or a whole folder for convenience. Only the lints and
  consistency checks read every source, and nothing else depends on them.
  Group tests by what they need: one target per spec or module, not one for
  all.
- **No volatile content.** What others build on holds no line numbers,
  absolute or sandbox paths, or names derived from them: they change without
  a change in meaning and everything behind them runs again. This counts for
  intermediate results and third-party packages too: pin or patch the cause.
- **Reuse is the default.** No `no-cache` or similar tag, no flag that turns
  a cache off. An exception carries its reason and `hermeticity: allow`.
- **Instrument, optimize and rebuild only the own code**, not the
  third-party packages, unless it is measured to pay off.
- **Split slow steps, declare their cores.** A step that runs things in
  parallel tells Bazel with `resource_set`; waiting tests run side by side.
  Parts are of similar length: one long test that needs many cores ends last.
- **One configuration.** A check's settings go on its own step (an aspect),
  not on a transition, which compiles all it depends on once more.
- **Measure.** After a change to the build, rules or test layout, compare a
  small edit and a fresh clone before and after (`--profile`); a slowdown is
  a defect: fix it or get the owner's decision.

`bazel test //:hermeticity` checks the flags, the tags and that the results
others build on are the same every time.

## 6. One worktree per session

Several sessions work at the same time, so each has a git worktree of its
own; the main checkout belongs to the owner and stays on `main`.

- **Start** with the `EnterWorktree` tool, or `git worktree add
  .claude/worktrees/<topic> -b <topic> origin/main`, before the first edit. A
  Claude Code hook (`.claude/hooks/worktree.sh`) stops the first edit in the
  main checkout.
- **The cache is shared** by every worktree (`--disk_cache` in `.bazelrc`):
  never give a worktree a cache of its own.
- **Touch only the own worktree.** Changes found elsewhere belong to another
  session: leave them as they are.
- **Finish** by bringing the branch up to date with `origin/main`, running
  `bazel test //:ci` and pushing. Then remove the worktree with its build
  folder: `bazel clean --expunge` in it, then `git worktree remove`.

# Public targets

<!-- begin generated: public targets (bazel run //:docs; do not edit) -->

| Command                             | Effect                                                                                                                        |
| ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `bazel build //:spec`               | HTML specification: `bazel-bin/spec/spec/index.html`                                                                          |
| `bazel build //:spec.pdf`           | PDF specification, typeset with Typst: `bazel-bin/spec/<project>-spec.pdf`                                                    |
| `bazel test //:ontology.check`      | The spec's ontology chapter and diagram are rendered from the current ontology                                                |
| `bazel test //:traceability`        | Checks the trace (fails on gaps) and lists open ends                                                                          |
| `bazel test //:docs.check`          | README.md, CLAUDE.md and the spec show the current public targets and call no private target; CI runs only `bazel test //:ci` |
| `bazel test //:hermeticity`         | The build is hermetic: no host tools or environment in actions, no network, pinned downloads, reproducible outputs            |
| `bazel test //:lint.starlark`       | Every BUILD, .bzl and MODULE file is formatted and free of lint findings (buildifier)                                         |
| `bazel test //:lint.python`         | Every Python file is formatted and free of lint findings (ruff)                                                               |
| `bazel test //:lint.shell`          | Every shell script (`.sh`, git hooks) is formatted and free of lint findings (shfmt, shellcheck)                              |
| `bazel test //:lint.json`           | Every JSON file is formatted and free of lint findings (dprint)                                                               |
| `bazel test //:lint.yaml`           | Every YAML file is formatted and free of lint findings (dprint, yamllint)                                                     |
| `bazel test //:lint.markdown`       | Every Markdown file is formatted and free of lint findings (dprint)                                                           |
| `bazel test //:lint.toml`           | Every TOML file is formatted and free of lint findings (dprint)                                                               |
| `bazel test //:lint.rst`            | Every reStructuredText file is free of style findings (sphinx-lint; checks only, never rewrites)                              |
| `bazel test //:lint.github_actions` | The GitHub Actions workflows are valid (actionlint)                                                                           |
| `bazel test //:lint.wording`        | No text in any file starts with a question word that asks nothing (checks only, never rewrites)                               |
| `bazel test //:lint`                | Every lint: each public test `lint.<type>`                                                                                    |
| `bazel test //:ci`                  | The whole CI, locally and on GitHub: every public target builds, every public test passes                                     |
| `bazel run //:ontology`             | Renders the ontology (`spec/ontology.yaml`, LinkML) into the spec's ontology chapter and diagram                              |
| `bazel run //:docs`                 | Renders the public targets into README.md and CLAUDE.md                                                                       |
| `bazel run //:copier -- update`     | Merges template changes into the repository                                                                                   |
| `bazel run //:format.starlark`      | Formats every BUILD, .bzl and MODULE file in place and fixes what `lint.starlark` finds where possible                        |
| `bazel run //:format.python`        | Formats every Python file in place and fixes what `lint.python` finds where possible                                          |
| `bazel run //:format.shell`         | Formats every shell script in place and fixes what `lint.shell` finds where possible                                          |
| `bazel run //:format.json`          | Formats every JSON file in place and fixes what `lint.json` finds where possible                                              |
| `bazel run //:format.yaml`          | Formats every YAML file in place and fixes what `lint.yaml` finds where possible                                              |
| `bazel run //:format.markdown`      | Formats every Markdown file in place and fixes what `lint.markdown` finds where possible                                      |
| `bazel run //:format.toml`          | Formats every TOML file in place and fixes what `lint.toml` finds where possible                                              |
| `bazel run //:format`               | Every formatter: each public run target `format.<type>`, one after the other                                                  |

<!-- end generated: public targets -->

`bazel test //:ci` is the whole CI; run it before pushing.

# Extending the build and CI

The project extends the build and CI only through files of its own, which
template updates never change:

| Need                        | Project-owned file                                              |
| --------------------------- | --------------------------------------------------------------- |
| code, libraries, tests      | the project's own packages (e.g. `compiler/BUILD.bazel`)        |
| public targets, spec inputs | `project.bzl` (`project_public_targets()`, `PROJECT_SPEC_SRCS`) |
| lints and formatters        | `linter()` in a package; public `lint.<type>`, `format.<type>`  |
| file types for linters      | `project.MODULE.bazel` (`workspace_sources(groups = ...)`)      |
| Bazel module dependencies   | `project.MODULE.bazel`                                          |
| Bazel flags                 | `project.bazelrc`                                               |
| Python packages             | `third_party/python_project/` (hub `@project_pypi`)             |
| CI checks                   | public tests in `project.bzl`; `//:ci` collects them            |
| secrets (tokens, keys)      | `fnox.toml` (encrypted; see "Secrets")                          |

Template functionality comes only from `//tools/api` (`defs.bzl`:
`public()`, `linter()`, `plantuml_diagram`, the pinned `TOOLS`;
`repositories.bzl`: `workspace_sources`), the template's stable API;
`//:docs.check` rejects project files that load other template files. Step
by step, with examples: "Template lifecycle" → "Extending" in the
Repository chapter (`spec/repository/template.rst`).

# Specification

The concept is specified in `spec/chapters/` (reStructuredText, PlantUML
diagrams in `spec/diagrams/`). **The spec is a place for human
understanding:** people write it; AI assistants correct language and markup,
draw diagrams from the text and keep IDs, links and references consistent,
but do not change its meaning on their own. Propose content changes instead
of making them.

- **Ontology first.** `spec/ontology.yaml` (LinkML) defines the project's
  concepts, their relations and rules; it is the core everything else is
  built around. Every conceptual change starts there: show the owner the
  whole ontology with the change in place, keep it small and free of
  special cases, and define new terms in its concepts rather than beside
  them. `bazel run //:ontology` renders the ontology chapter and diagram
  (relations and rules as plain sentences); `bazel test //:ontology.check`
  fails when they are stale.
- **Traceability** with sphinx-needs; links go one way, the reverse is shown
  automatically:

  | Directive   | ID                  | Fields and links                                   |
  | ----------- | ------------------- | -------------------------------------------------- |
  | `.. uc::`   | `UC-<NAME>`         | `:actor:`                                          |
  | `.. req::`  | `REQ-<AREA>-<NAME>` | `:satisfies:` UCs, `:rationale:`, `:verification:` |
  | `.. dec::`  | `DEC-<NAME>`        | `:status:`, `:affects:` REQs or UCs                |
  | `.. test::` | `TEST-<NAME>`       | `:verifies:` REQs                                  |

  IDs carry meaning, not numbers: `<NAME>` is a few uppercase words saying
  what the need is about (`UC-CHECK-CHANGES`, `REQ-CI-ONE-TARGET`,
  `DEC-LOCAL-CI-FIRST`); `conf.py` enforces the form. IDs are never reused;
  reference a need with ``:need:`REQ-CI-ONE-TARGET` ``.
  Requirements state *shall/should/may*; decisions follow the ADR form
  (Context, Decision, Alternatives, Consequences; *proposed*, *accepted* or
  *superseded*).
- **Diagrams:** `.. uml:: ../diagrams/<name>.puml` with a `:caption:`.
- **Open points:** `.. todo::`, never inside a table cell (breaks the PDF).
- New chapters go into the `toctree` in `spec/index.rst`.

# Continuous integration

`bazel test //:ci` is the whole CI: every public target builds, every public
test passes (`public_suites()` in `tools/public/defs.bzl` collects them). A
new public target joins CI by itself; a project's tests count once they are
reachable from a public test. Every file type has one linter, the project's
too: `bazel test //:lint.<type>` checks, `bazel run //:format.<type>` fixes
where it can (Starlark, Python, shell, JSON, YAML, Markdown, TOML; rst and
the workflows are checked only). `bazel test //:lint` runs every lint,
`bazel run //:format` every formatter. `.github/workflows/ci.yml` only checks out, sets up Bazel
and runs that command (`//:docs.check` enforces it). GitHub runs it only when
the repository variable `CI_JOBS` is `ci` or `all`, or by hand. Locally the
pre-push hook (`.githooks/pre-push`) runs it before every push.

# Secrets

Credentials reach the dev container, CI and AI agents one way: fnox with the
encrypted `fnox.toml` (Repository chapter, "Secrets"). People run
`fnox exec -- <command>` with their key from the `devcontainer-fnox` volume;
CI workflows use the `setup-fnox` action and the GitHub secret
`FNOX_AGE_KEY`. **AI agents** use secrets only through the `fnox` MCP server
(`.mcp.json`; its `exec` tool, limited to the secrets listed under `[mcp]`),
never the `fnox` command or the key. Secrets never reach Bazel actions;
`//:ci` needs none. Never print, log or commit a secret value.

# Agent skills

`.claude/skills/` holds skills adapted from Matt Pocock's set (see its
`README.md`). Typed by the owner: `/grill-me`, `/grill-with-docs`,
`/to-tickets`, `/implement`, `/handoff`, `/retro`. Picked up by the agent
when they fit: `tdd`, `diagnosing-bugs`, `review`, `prototype`, `ui-work`,
`ui-review`, `research`, `codebase-design`, `domain-modeling`, `pr`,
`writing-for-agents`.
`.claude/skills/CONVENTIONS.md` maps them onto this repository.

# Project-specific notes

<!-- Add instructions specific to this repository below this line.
     Everything above comes from the template; `copier update` keeps what you
     add here. -->

## This repository is the template

- **`template/` is the source of truth.** All generic files at the root are
  rendered from it. Never edit them at the root: change `template/`, commit,
  then sync with `bazel run //:copier -- update --defaults --vcs-ref HEAD`
  and commit again. CI fails when the root is out of sync.
- **Root-only files:** `copier.yml` (questions), `template/`,
  `.github/workflows/template.yml` (initializes new repos, tests the
  template), `tests/` (template tests, e.g. `tests/extension_points/run.sh`
  with its fixture; run by `template.yml`, ignored by Bazel here) and
  `.bazelignore`.
- **This repo's own content:** `spec/chapters/` and `spec/diagrams/` (except
  `style.iuml`) specify the template's behavior; `README.md` documents how to
  use the template; this section.
- **Project files are written once.** Copier never updates `project.bzl`,
  `project.MODULE.bazel`, `project.bazelrc`, `fnox.toml`, the project's Python lock,
  `spec/index.rst`, `spec/chapters/` or the project diagrams in existing
  repos. Never make a template file depend on something new in
  them (e.g. a new symbol loaded from `project.bzl`); existing repos would
  break. `tests/extension_points/run.sh` checks the update path.
- **Keep the template generic.** No project names or content in `template/`;
  anything that varies per project is a copier question.
- **Keep the docs in sync.** The "Repository" chapter
  (`template/spec/repository/`), `template/CLAUDE.md.jinja` and
  `template/README.md.jinja` describe every generated repo; update them with
  each structural change, and this spec's requirements with each behavioral
  change.
- **Test with another name too:** render an example
  (`bazel run //:copier -- copy --vcs-ref HEAD --defaults --data project_name=try-it . /tmp/try-it`)
  and build it; CI does the same.
