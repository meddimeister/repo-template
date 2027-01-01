# repo-template

[Copier](https://copier.readthedocs.io) template for new idea repos. This
repository is itself generated from the template, so it has everything a
generated repo has:

- hermetic Bazel build (Bazelisk is the only prerequisite)
- specification in reStructuredText + PlantUML, built with `bazel build //:spec`
  (HTML) and `bazel build //:spec.pdf` (PDF, typeset with Typst)
- `CLAUDE.md` with the ground rules: hermetic builds, and generic changes are
  proposed back to this template
- the spec's "Repository" chapter documents the generated repository itself
  (folder structure, Bazel, dev container, CI, template lifecycle)
- CI is one Bazel target: `bazel test //:ci` builds every public target and
  runs every public test, locally (also as a git pre-push hook) and on
  GitHub. On GitHub it runs only when
  elected (the `CI_JOBS` repository variable, or by hand), so nothing is
  spent by default
- projects extend the build and CI only through files of their own
  (`project.bzl` for public targets, `project.MODULE.bazel`, `project.bazelrc`,
  `third_party/python_project/`), which
  template updates never touch
- secrets (access tokens) for the dev container, CI and AI agents in one
  way: fnox with an encrypted `fnox.toml`; agents use them only through
  fnox's MCP server
- AI agents that report at manager level, with skills adapted from Matt
  Pocock's set (`.claude/skills/`: grilling, tickets, TDD, review, ...),
  matched to the spec, Bazel and GitHub
- dev container with Bazelisk, buildifier, Live Preview, a PDF viewer,
  Claude Code (persistent sessions and shell history) and the GitHub CLI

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
   cd /tmp/try-it && bazel test //:ci
   ```

## CI

`bazel test //:ci` is this repository's CI, as in every generated repo; on
GitHub it runs when the `CI_JOBS` repository variable is `ci` or `all`, or by
hand.

In addition, `template.yml` checks that the root is in sync with `template/`,
that a freshly rendered example passes `bazel test //:ci`, and that the
project extension points survive a template update. On GitHub it runs only
when `CI_JOBS` lists `template` (or is `all`), or when started by hand.
