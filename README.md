# repo-template

[Copier](https://copier.readthedocs.io) template for new idea repos:

* hermetic Bazel build (Bazelisk is the only prerequisite)
* specification in reStructuredText + PlantUML, built with `bazel build //spec`
  (HTML) and `bazel build //spec:pdf` (PDF, typeset with Typst)
* `CLAUDE.md` with the ground rules: hermetic builds, and generic changes are
  proposed back to this template
* the spec's "Repository" chapter documents the generated repository itself
  (folder structure, Bazel, dev container, CI, template lifecycle)
* CI in GitHub Actions format (`.github/workflows/ci.yml`) that also runs
  locally with act: `bazel run //tools/ci:local`, in the background; the spec
  job only runs when spec inputs changed
* dev container with Bazelisk, buildifier, Live Preview, a PDF viewer,
  Claude Code (persistent sessions and shell history) and Docker for the
  local CI

The project files live in [`template/`](template/); [`copier.yml`](copier.yml)
defines the questions.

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
copier update
```

Conflicts are left as inline markers, like a git merge.

## Working on the template

Render the current working copy and build it:

```sh
copier copy --vcs-ref HEAD --defaults --data project_name=try-it . /tmp/try-it
cd /tmp/try-it && bazel build //...
```

Pushes to `main` run the same check in CI.

`.github/` at the root (except `template.yml`) must stay identical to
`template/.github/`: GitHub copies the root when "Use this template" is used,
and initialization cannot modify workflow files. CI checks this. Files ending in `.jinja` are
rendered; all other files are copied verbatim, so Bazel/Starlark sources need
no escaping.
