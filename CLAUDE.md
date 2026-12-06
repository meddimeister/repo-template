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
  `bazel run //:requirements.update`, downloads with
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
experiments) stays in this repo.

## 3. Public entry points live in the root BUILD.bazel

Everything a person or CI calls is declared in the root `BUILD.bazel` with
`entry_point()` and called as `//:<name>`; nothing else is public. The rest is
plumbing, and each kind has a fixed place:

| Place                  | Holds                                                          |
| ---------------------- | -------------------------------------------------------------- |
| `BUILD.bazel` (root)   | the entry points, and only those                               |
| `tools/<tool>/`        | one package per tool: pinned binary or package wrapper, Bazel rules (`defs.bzl`), scripts, checks |
| `third_party/<lang>/`  | pinned dependencies                                            |
| `spec/`                | the specification and the targets that build it               |
| `.github/`             | workflow definitions; they call entry points or wildcards (`//...`) |

Plumbing targets are visible to the root package and to the plumbing that
uses them, never public. The entry points are rendered into `README.md`,
`CLAUDE.md` and the spec; `bazel test //:entry_points.test` fails when the
lists differ, or when a document shows a `bazel build|test|run` command that
calls plumbing. To add one: declare it with `entry_point()` (project-specific
ones at the end of the root `BUILD.bazel`), then run
`bazel run //:entry_points.update`.

# Entry points

<!-- entry-points:begin (generated from BUILD.bazel by `bazel run //:entry_points.update`; do not edit) -->
| Command | What it does |
| --- | --- |
| `bazel build //:spec` | HTML specification: `bazel-bin/spec/spec/index.html` |
| `bazel build //:pdf` | PDF specification, typeset with Typst: `bazel-bin/spec/<project>-spec.pdf` |
| `bazel build //:diagrams` | Standalone SVG diagrams: `bazel-bin/spec/diagrams/` |
| `bazel build //:needs` | All needs and their links: `bazel-bin/spec/needs.json` |
| `bazel test //:traceability` | Checks the trace (fails on gaps) and lists open ends |
| `bazel test //:entry_points.test` | README.md, CLAUDE.md and the spec show exactly these entry points |
| `bazel test //:actionlint` | The GitHub Actions workflows are valid |
| `bazel test //:requirements.test` | The Python lock file matches `requirements.in` (needs network access to PyPI) |
| `bazel run //:ci` | Runs the CI workflow locally with act, in the background; `-- status`, `-- logs`, `-- stop`, `-- --foreground`, `-- --all` |
| `bazel run //:copier -- update` | Merges template changes into the repository |
| `bazel run //:requirements.update` | Re-pins the Python dependencies after editing `third_party/python/requirements.in` |
| `bazel run //:entry_points.update` | Renders this list into README.md and CLAUDE.md |
<!-- entry-points:end -->

`bazel test //...` runs every check at once.

# Bazel setup

Bazelisk is the only prerequisite: it runs the Bazel version pinned in
`.bazelversion`. Bazel then downloads and pins every tool itself.

| File / directory       | Purpose                                                        |
| ---------------------- | -------------------------------------------------------------- |
| `MODULE.bazel`         | Dependencies: rules_python (hermetic Python 3.13, pip hub `@pypi`), rules_java, the PlantUML jar (`http_jar` + `sha256`) |
| `MODULE.bazel.lock`    | Resolved module graph; Bazel updates it, commit the changes    |
| `.bazelrc`             | Strict action environment, remote JDK 21 for build and tools, script bootstrap for `py_binary` tools |
| `third_party/python/`  | `requirements.in` (direct deps) and the hash-pinned `requirements_lock.txt` |
| `tools/sphinx/`        | `sphinx_docs` rule, hermetic `sphinx-build`, local Sphinx extensions |
| `tools/plantuml/`      | `plantuml_diagram` rule and the hermetic `plantuml` binary     |
| `tools/ci/`            | Local CI runner (act) and the workflow lint test (actionlint)  |
| `tools/copier/`        | Pinned copier: `bazel run //:copier -- update` pulls in template changes |
| `tools/traceability/`  | Trace check over `needs.json` (later also code and tests)      |
| `tools/entrypoints/`   | `entry_point()` macro, rendering of the entry points into the docs and the spec, its check |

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
- **Python dependencies:** edit `third_party/python/requirements.in`, run
  `bazel run //:requirements.update`, add the package to the
  `deps` of the target that uses it (e.g. `@pypi//<name>`). `bazel test //...`
  checks that the lock file is current; this test needs network access to
  PyPI.

# Specification

The concept is specified in `spec/` as reStructuredText with PlantUML
diagrams. **The spec is a place for human understanding:** people write it;
AI assistants correct language and markup, draw diagrams from the text and
keep IDs, links and references consistent, but do not change its meaning on
their own. Propose content changes instead of making them.

Build it with `//:spec` (HTML), `//:pdf`, `//:diagrams` and `//:needs`; check
the trace with `//:traceability` (see "Entry points").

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

- The pipeline (documented job by job in the "Continuous integration" page
  of the Repository chapter): **changes** decides what to run from the files
  changed since the base commit; **build** builds and tests everything except
  the spec documents, so every test target, `//:traceability` included, runs
  on every change; **spec**
  builds the spec, only when spec inputs changed (the `SPEC_PATHS` pattern in
  the workflow). Extend `SPEC_PATHS` if the spec gains new inputs.
- **GitHub runs only elected jobs**, so nothing is spent by default: on push
  and pull request the jobs listed in the repository variable `CI_JOBS`
  (space-separated, or `all`; set in the repository settings or with
  `gh variable set CI_JOBS --body "build"`),
  by hand ("Run workflow" or `gh workflow run ci.yml -f spec=true`) the jobs
  ticked. Every job carries this gate; give new jobs the same `if:`.
- Both build jobs use `.github/actions/setup-bazel` (pinned Bazelisk, shared
  download and action caches).
- **Local CI:** `bazel run //:ci` runs the same workflow with act in
  Docker, in the background. `-- status`, `-- logs`, `-- stop`;
  `-- --foreground` to watch, `-- --all` to skip change detection. State and
  logs in `.ci/` (git-ignored). Locally every job runs (`CI_JOBS=all`). Run it
  before pushing larger changes.
- `bazel test //:actionlint` lints the workflows.
- Keep `ci.yml` generic; project-specific jobs go into a separate workflow.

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
  template) and `.bazelignore`.
- **This repo's own content:** `spec/chapters/` and `spec/diagrams/` (except
  `style.iuml`) specify the template's behavior; `README.md` documents how to
  use the template; this section.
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
