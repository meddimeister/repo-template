# repo-template

[Copier](https://copier.readthedocs.io) template for new idea repos. This
repository is itself generated from the template, so it has everything a
generated repo has:

* hermetic Bazel build (Bazelisk is the only prerequisite)
* specification in reStructuredText + PlantUML, built with `bazel build //:spec`
  (HTML) and `bazel build //:pdf` (PDF, typeset with Typst)
* `CLAUDE.md` with the ground rules: hermetic builds, and generic changes are
  proposed back to this template
* the spec's "Repository" chapter documents the generated repository itself
  (folder structure, Bazel, dev container, CI, template lifecycle)
* CI in GitHub Actions format (`.github/workflows/ci.yml`) that runs locally
  with act: `bazel run //:ci`, in the background; the spec job only
  runs when spec inputs changed. On GitHub, jobs run only when elected (the
  `CI_JOBS` repository variable, or by hand), so nothing is spent by default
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

All commands are entry points declared in the root `BUILD.bazel`:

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

CI (`template.yml`) checks that the root is in sync with `template/` and that
a freshly rendered example builds. On GitHub it runs only when the `CI_JOBS`
repository variable lists `template` (or is `all`), or when started by hand.
