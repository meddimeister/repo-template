# repo-template

Copier template for new idea repos: hermetic Bazel build, Sphinx/PlantUML specification, dev container and CI that also runs locally.

This file tells AI assistants (and humans) how this repository works. Read the
ground rules first; they apply to every change. The "Repository" chapter of
the spec (`spec/repository/`) describes the architecture in more depth.

# Ground rules

## 1. All builds MUST be hermetic

Every build and test runs through Bazel and depends only on inputs that Bazel
fetches and pins itself. Concretely:

- **No host tools.** Actions never rely on programs from the host `PATH`
  (no `use_default_shell_env`, no `--action_env` passthrough). Every tool is a
  Bazel target: pinned Python packages in `third_party/python/`, the
  rules_java remote JDK, jars and archives via `http_*` rules with a `sha256`.
- **Everything pinned.** New dependencies get an exact version and an
  integrity hash (Bazel module versions in `MODULE.bazel`, Python packages via
  the lock file in `third_party/python/`, downloads with
  `sha256`). Never "latest".
- **No network inside actions.** Downloads happen in repository rules or
  module extensions, never at build time (e.g. no tool fetching its own
  packages).
- **Reproducible outputs.** No timestamps, absolute paths or random values in
  outputs; pin them (see `tools/sphinx/reproducible_pdf.py`).
- **Docker is orchestration, not a build input.** The local CI runner
  (`bazel run //:ci`) starts containers on the host's Docker; the
  builds inside them follow the same rules.
- **Verify.** A change is done when `bazel build //...` and `bazel test //...`
  pass. If a tool cannot be made hermetic, stop and discuss it instead of
  working around this rule.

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
- CI: `.github/` and `tools/ci/`
- the "Repository" chapter of the spec: `spec/repository/`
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
experiments) stays in this repo. The project extends the build and CI only
through files the template creates once and never changes again (or does not
create at all), so template updates never touch them:

| Need                         | Project-owned file                                         |
| ---------------------------- | ---------------------------------------------------------- |
| code, libraries, tests       | the project's own packages (e.g. `compiler/BUILD.bazel`); `//...` and CI pick them up |
| public targets               | `project.bzl`: `public()` calls in `project_public_targets()` |
| Bazel module dependencies    | `project.MODULE.bazel` (included by `MODULE.bazel`)        |
| Bazel flags                  | `project.bazelrc` (imported by `.bazelrc`)                 |
| Python packages              | `third_party/python_project/requirements.in` and its lock (hub `@project_pypi`) |
| CI jobs                      | `.github/workflows/project.yml` (optional): runs with `bazel run //:ci`, rendered into the docs |
| further spec inputs          | `PROJECT_SPEC_SRCS` in `project.bzl` (labels for the Sphinx build) and `.github/project-spec-paths` (optional: one regex per line, added to `SPEC_PATHS`) |

Step by step, with examples (a public target, a Python package, a
`project.yml` job): "Template lifecycle" → "How to extend" in the
Repository chapter of the spec (`spec/repository/template.rst`).

## 3. Public targets live in the root BUILD.bazel

Everything a person or CI calls is a **public target**: declared with
`public()` in the root `BUILD.bazel` or in `project.bzl`, and called as
`//:<name>`. All other targets are
**private**, and each kind has a fixed place:

| Place                  | Holds                                                          |
| ---------------------- | -------------------------------------------------------------- |
| `BUILD.bazel` (root)   | the template's public targets, and only those                  |
| `project.bzl`          | the project's public targets (called from the root `BUILD.bazel`) |
| `tools/<tool>/`        | private: one package per tool, with its pinned binary or package wrapper, Bazel rules (`defs.bzl`), scripts, checks |
| `third_party/<lang>/`  | private: pinned dependencies                                   |
| `spec/`                | private: the specification and the targets that build it      |
| `<package>/`           | private: the project's own code, libraries and tests           |
| `.github/`             | workflow definitions; they call public targets or wildcards (`//...`) |

Private targets are visible to the root package and to the private targets
that use them, never public. The public targets and the CI pipeline are
rendered into `README.md`, `CLAUDE.md` and the spec; `bazel test //:docs.check`
fails when they differ from the sources, or when a document or workflow shows
a `bazel build|test|run` command that calls a private target. To add a public
target: declare it with `public()` in `project.bzl` (the root `BUILD.bazel`
is the template's), then run `bazel run //:docs`.

# Public targets

<!-- begin generated: public targets (bazel run //:docs; do not edit) -->
| Command | What it does |
| --- | --- |
| `bazel build //:spec` | HTML specification: `bazel-bin/spec/spec/index.html` |
| `bazel build //:spec.pdf` | PDF specification, typeset with Typst: `bazel-bin/spec/<project>-spec.pdf` |
| `bazel test //:traceability` | Checks the trace (fails on gaps) and lists open ends |
| `bazel test //:docs.check` | README.md, CLAUDE.md and the spec show the current public targets and CI pipeline, and call no private target |
| `bazel test //:ci.lint` | The GitHub Actions workflows are valid (actionlint) |
| `bazel run //:ci` | Runs the CI pipeline locally with act, in the background; `-- status`, `-- logs`, `-- stop`, `-- --foreground`, `-- --all` |
| `bazel run //:docs` | Renders the public targets and the CI pipeline into README.md and CLAUDE.md |
| `bazel run //:copier -- update` | Merges template changes into the repository |
<!-- end generated: public targets -->

`bazel test //...` runs every check at once.

# Bazel setup

Bazelisk is the only prerequisite: it runs the Bazel version pinned in
`.bazelversion`. Bazel then downloads and pins every tool itself.

| File / directory       | Purpose                                                        |
| ---------------------- | -------------------------------------------------------------- |
| `MODULE.bazel`         | Dependencies: rules_python (hermetic Python 3.13, pip hubs `@pypi` and `@project_pypi`), rules_java, the PlantUML jar (`http_jar` + `sha256`); includes `project.MODULE.bazel` |
| `MODULE.bazel.lock`    | Resolved module graph; Bazel updates it, commit the changes    |
| `.bazelrc`             | Strict action environment, remote JDK 21 for build and tools, script bootstrap for `py_binary` tools |
| `third_party/python/`  | The template's tool packages: `requirements.in` (direct deps) and the hash-pinned `requirements_lock.txt` |
| `third_party/python_project/` | The project's packages (`@project_pypi`), same layout; owned by the project |
| `tools/sphinx/`        | `sphinx_docs` rule, hermetic `sphinx-build`, local Sphinx extensions |
| `tools/plantuml/`      | `plantuml_diagram` rule and the hermetic `plantuml` binary     |
| `tools/ci/`            | Local CI runner (act) and the workflow lint test (actionlint)  |
| `tools/copier/`        | Pinned copier: `bazel run //:copier -- update` pulls in template changes |
| `tools/traceability/`  | Trace check over `needs.json` (later also code and tests)      |
| `tools/docs/`          | `public()` macro; renders the public targets and the CI pipeline into README, CLAUDE.md and the spec, and checks them |

- **`sphinx_docs(name, conf, srcs, builder, options, out)`** renders a Sphinx
  project. `builder = "html"` (default) produces a directory,
  `builder = "typstpdf"` a single PDF, `builder = "needs"` a single
  `needs.json` (sphinx-needs). Sphinx warnings fail the build unless
  `warnings_as_errors = False`. `options` overrides `conf.py` values
  (`-D key=value`).
- **`plantuml_diagram(name, srcs, includes, format)`** renders standalone
  `.puml` files to SVG or PNG, one diagram per file.
- **PlantUML** runs on the Bazel-managed JDK with its built-in Smetana layout
  engine, so Graphviz is not needed.
- **Sphinx extensions** in `tools/sphinx/`: `plantuml_images.py` makes
  diagrams work in the PDF builder, `reproducible_pdf.py` pins the PDF
  timestamp.
- **Python dependencies:** the project's go into
  `third_party/python_project/requirements.in`; re-pin with the private target
  `requirements.update` in that package (it needs network access) and add the
  package to the `deps` of the target that uses it (`@project_pypi//<name>`).
  `third_party/python/` holds the template's tool packages (`@pypi`) and is
  changed in the template only.

# Specification

The concept is specified in `spec/` as reStructuredText with PlantUML
diagrams. **The spec is a place for human understanding:** people write it;
AI assistants correct language and markup, draw diagrams from the text and
keep IDs, links and references consistent, but do not change its meaning on
their own. Propose content changes instead of making them.

Build it with `//:spec` (HTML) and `//:spec.pdf`; check the trace with
`//:traceability` (see "Public targets").

```
spec/
  conf.py              Sphinx configuration (HTML theme, PDF settings, need types)
  index.rst            title page and table of contents
  chapters/            the project's chapters (project-owned):
    introduction.rst     Motivation, Goal, Current status
    use_cases.rst        Actors, overview diagram, use cases (.. uc::)
    requirements.rst     requirements (.. req::)
    design.rst           how it works, structured freely
    decisions.rst        decision records (.. dec::)
    open_questions.rst   open points and the list of all todos
    glossary.rst         terms
  repository/          the "Repository" chapter: architecture of this repo (template-owned)
  diagrams/*.puml      PlantUML diagrams, one per file
  diagrams/style.iuml  shared diagram style (!include style.iuml)
  _typst/              PDF layout (base.typ), admonition/code styles (deps.typ, codly.typ)
```

Conventions:

- **Traceability** with sphinx-needs: use cases, requirements, decisions and
  tests are needs with a fixed ID, linked in one direction (the reverse is
  shown automatically). No hand-written trace tables.

  | Directive    | ID                 | Fields and links                                   |
  | ------------ | ------------------ | -------------------------------------------------- |
  | `.. uc::`    | `UC-<n>`           | `:actor:`                                          |
  | `.. req::`   | `REQ-<area>-<nnn>` | `:satisfies:` UCs, `:rationale:`, `:verification:` |
  | `.. dec::`   | `DEC-<nnn>`        | `:status:`, `:affects:` REQs or UCs                |
  | `.. test::`  | `TEST-<name>`      | `:verifies:` REQs                                  |

  The build fails on missing or malformed IDs, dead links, links to the wrong
  type, and requirements that satisfy no use case; `bazel test //:traceability`
  checks this quickly, also fails on use cases without requirements, and lists
  open ends (requirements without tests, proposed decisions). Reference a need with
  ``:need:`REQ-GEN-001` ``. IDs are never reused.
- **Use cases** are light: actor, a name stating the goal, a short story.
- **Requirements** state *shall/should/may*, with a rationale and a
  verification method (Test, Inspection, Analysis, Demonstration).
- **Decisions** follow the ADR form: *Context*, *Decision*, *Alternatives*,
  *Consequences*; status *proposed*, *accepted* or *superseded*.
- **Diagrams:** `.. uml:: ../diagrams/<name>.puml` with a `:caption:`, or an
  inline `.. uml::` block for small ones.
- **Open points:** `.. todo::` directives; `chapters/open_questions.rst` lists
  them all. Do not put a `.. todo::` inside a table cell: the PDF builder
  (typsphinx) generates invalid Typst for it.
- New chapters must be added to the `toctree` in `index.rst`, or Sphinx warns
  and the build fails.

# Continuous integration

`.github/workflows/ci.yml` (GitHub Actions format) is the single CI
definition:

- The pipeline, generated from `ci.yml` and the root `BUILD.bazel` (also in
  the "Continuous integration" page of the spec, with a diagram):

<!-- begin generated: CI pipeline (bazel run //:docs; do not edit) -->
| Job | Runs after | Steps | Public targets |
| --- | --- | --- | --- |
| **Detect changes** (`changes`) | - | Check out<br>Detect changes | none |
| **Build and test** (`build`) | changes | Check out<br>Set up Bazel<br>Build: `bazel build -- //... -//spec/...`<br>Test: `bazel test -- //... -//spec/...` | `//:traceability`, `//:docs.check`, `//:ci.lint` |
| **Specification (when affected)** (`spec`) | changes | Check out<br>Set up Bazel<br>Build the specification: `bazel build //spec/...`<br>Upload the specification | `//:spec`, `//:spec.pdf` |
<!-- end generated: CI pipeline -->

- **changes** decides from the files changed since the base commit whether the
  spec is affected (the `SPEC_PATHS` pattern in the workflow; the project adds
  patterns for further spec inputs in `.github/project-spec-paths`). **build** runs on every change, so every test,
  `//:traceability` included, runs each time; **spec** only when affected.
- **GitHub runs only elected jobs**, so nothing is spent by default: on push
  and pull request the jobs listed in the repository variable `CI_JOBS`
  (space-separated, or `all`; set in the repository settings or with
  `gh variable set CI_JOBS --body "build"`),
  by hand ("Run workflow" or `gh workflow run ci.yml -f spec=true`) the jobs
  ticked. Every job carries this gate; give new jobs the same `if:`.
- Jobs call public targets or wildcards only; give every job a `name:`.
- Both build jobs use `.github/actions/setup-bazel` (pinned Bazelisk, shared
  download and action caches).
- **Local CI:** `bazel run //:ci` runs the same workflow with act in
  Docker, in the background. `-- status`, `-- logs`, `-- stop`;
  `-- --foreground` to watch, `-- --all` to skip change detection. State and
  logs in `.ci/` (git-ignored). Locally every job runs (`CI_JOBS=all`). Run it
  before pushing larger changes.
- `bazel test //:ci.lint` lints the workflows.
- **Project jobs** go into `.github/workflows/project.yml`, never into
  `ci.yml` (the template's). `bazel run //:ci` runs both, the docs render
  both, and the same rules apply: the `CI_JOBS` gate on every job, a `name:`,
  public targets or wildcards only.

# Dev container

`.devcontainer/` defines the development environment (e.g. VS Code "Reopen in
Container"). Base image: Ubuntu 24.04 (`mcr.microsoft.com/devcontainers/base`).

- **Features** (pinned in `devcontainer-lock.json`): Bazelisk as `bazel` plus
  buildifier, fonts for PlantUML (`fontconfig`, `fonts-dejavu-core`), Node (an exact version) and
  the Claude Code CLI, persistent shell history, the Docker CLI using the
  host's Docker engine (for the local CI), and the GitHub CLI `gh` (an exact
  version).
- **Volumes** survive rebuilds: `~/.cache` (Bazel and Bazelisk downloads and
  build cache) and Claude Code's state (`CLAUDE_CONFIG_DIR=/home/vscode/.claude`:
  login, settings, sessions; resume with `claude --continue` or `--resume`),
  and the `gh` login (`GH_CONFIG_DIR=/home/vscode/.gh`, one volume shared by
  all repositories: `gh auth login` once).
- **Extensions:** Bazel, Live Preview (open `bazel-bin/spec/spec/index.html`
  with "Live Preview: Show Preview"), PDF viewer, Claude Code.
- Volume roots are created by Docker as root; `onCreateCommand` hands them to
  the `vscode` user. If a tool reports `permission denied` under `~/.cache`,
  run `sudo chown vscode:vscode ~/.cache`.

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
  `project.MODULE.bazel`, `project.bazelrc` or the project's Python lock in
  existing repos. Never make a template file depend on something new in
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
