# repo-template

[Copier](https://copier.readthedocs.io) template for new idea repos. This
repository is itself generated from the template, so it has everything a
generated repo has:

* hermetic Bazel build (Bazelisk is the only prerequisite)
* specification in reStructuredText + PlantUML, built with `bazel build //:spec`
  (HTML) and `bazel build //:spec.pdf` (PDF, typeset with Typst)
* `CLAUDE.md` with the ground rules: hermetic builds, and generic changes are
  proposed back to this template
* the spec's "Repository" chapter documents the generated repository itself
  (folder structure, Bazel, dev container, CI, template lifecycle)
* CI in GitHub Actions format (`.github/workflows/ci.yml`) that runs locally
  with act: `bazel run //:ci`, in the background; the spec job only
  runs when spec inputs changed. On GitHub, jobs run only when elected (the
  `CI_JOBS` repository variable, or by hand), so nothing is spent by default
* projects extend the build and CI only through files of their own
  (`project.bzl` for public targets, `project.MODULE.bazel`, `project.bazelrc`,
  `third_party/python_project/`, `.github/workflows/project.yml`), which
  template updates never touch
* AI agents that report at manager level, with skills adapted from Matt
  Pocock's set (`.claude/skills/`: grilling, tickets, TDD, review, ...),
  matched to the spec, Bazel and GitHub
* dev container with Bazelisk, buildifier, Live Preview, a PDF viewer,
  Claude Code (persistent sessions and shell history), the GitHub CLI and
  Docker for the local CI

The template lives in [`template/`](template/); [`copier.yml`](copier.yml)
defines the questions. Everything else at the root is this repository's own
rendered project.

## Start a new repo

**On GitHub:** click **Use this template** → **Create a new repository**, and
give it a name and description. The `Template` workflow then renders the
template in the new repo (name and description become the answers) and
commits the result. Pull once that commit appears.

**Locally:**

```sh
copier copy gh:meddimeister/repo-template my-idea
```

## Pull in template updates

Every generated repo records its template version in `.copier-answers.yml`.
To merge later template changes into it:

```sh
bazel run //:copier -- update
```

Conflicts are left as inline markers, like a git merge.

## Working on the template

Open this repository in its dev container ("Reopen in Container" in VS Code)
or use Bazelisk directly:

All commands are public targets, declared in the root `BUILD.bazel` (the
template's) and `project.bzl` (the project's):

<!-- begin generated: public targets (bazel run //:docs; do not edit) -->
| Command | What it does |
| --- | --- |
| `bazel build //:spec` | HTML specification: `bazel-bin/spec/spec/index.html` |
| `bazel build //:spec.pdf` | PDF specification, typeset with Typst: `bazel-bin/spec/<project>-spec.pdf` |
| `bazel test //:traceability` | Checks the trace (fails on gaps) and lists open ends |
| `bazel test //:docs.check` | README.md, CLAUDE.md and the spec show the current public targets and CI pipeline, and call no private target |
| `bazel test //:ci.lint` | The GitHub Actions workflows are valid (actionlint) |
| `bazel run //:ci` | Runs the CI pipeline locally with act, in the background; `-- status`, `-- logs`, `-- stop`, `-- --foreground`, `-- --all` |
| `bazel run //:docs` | Renders the public targets (README.md, CLAUDE.md) and the CI pipeline (README.md) |
| `bazel run //:copier -- update` | Merges template changes into the repository |
<!-- end generated: public targets -->

`bazel test //...` runs every check at once.

The specification in `spec/chapters/` defines how the template behaves; the
"Repository" chapter (`spec/repository/`) is rendered from the template like
in every other repo.

To change the template:

1. Edit `template/` (files ending in `.jinja` are rendered; all other files
   are copied verbatim, so Bazel/Starlark sources need no escaping) and
   commit.
2. Sync the root from its own template and commit the result:

   ```sh
   bazel run //:copier -- update --defaults --vcs-ref HEAD
   ```

3. Optionally render an example project with another name and build it:

   ```sh
   bazel run //:copier -- copy --vcs-ref HEAD --defaults --data project_name=try-it . /tmp/try-it
   cd /tmp/try-it && bazel build //... && bazel test //...
   ```

## CI

CI runs locally (`bazel run //:ci`); GitHub runs only the jobs listed in the
`CI_JOBS` repository variable, or started by hand. The pipeline, generated
from `.github/workflows/ci.yml` (the "Continuous integration" page of the spec
has it as a diagram):

<!-- begin generated: CI pipeline (bazel run //:docs; do not edit) -->
| Job | Runs after | Steps | Public targets |
| --- | --- | --- | --- |
| **Detect changes** (`changes`) | - | Check out<br>Detect changes | none |
| **Build and test** (`build`) | changes | Check out<br>Set up Bazel<br>Build: `bazel build -- //... -//spec/...`<br>Test: `bazel test -- //... -//spec/...` | `//:traceability`, `//:docs.check`, `//:ci.lint` |
| **Specification (when affected)** (`spec`) | changes | Check out<br>Set up Bazel<br>Build the specification: `bazel build //spec/...`<br>Upload the specification | `//:spec`, `//:spec.pdf` |
<!-- end generated: CI pipeline -->

In addition, `template.yml` checks that the root is in sync with `template/`
and that a freshly rendered example builds. On GitHub it runs only when
`CI_JOBS` lists `template` (or is `all`), or when started by hand.
