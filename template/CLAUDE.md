# Ground rules

These rules apply to every change in this repository, by humans and AI alike.

## 1. All builds MUST be hermetic

Every build and test runs through Bazel and depends only on inputs that Bazel
fetches and pins itself. Concretely:

- **No host tools.** Actions never rely on programs from the host `PATH`
  (no `use_default_shell_env`, no `--action_env` passthrough). Every tool is a
  Bazel target: pinned Python packages in `third_party/python/`, the
  rules_java remote JDK, jars and archives via `http_*` rules with a `sha256`.
- **Everything pinned.** New dependencies get an exact version and an
  integrity hash (Bazel module versions in `MODULE.bazel`, Python packages via
  `bazel run //third_party/python:requirements.update`, downloads with
  `sha256`). Never "latest".
- **No network inside actions.** Downloads happen in repository rules or
  module extensions, never at build time (e.g. no tool fetching its own
  packages).
- **Reproducible outputs.** No timestamps, absolute paths or random values in
  outputs; pin them (see `tools/sphinx/reproducible_pdf.py`).
- **Verify.** A change is done when `bazel build //...` and `bazel test //...`
  pass. If a tool cannot be made hermetic, stop and discuss it instead of
  working around this rule.

## 2. Generic changes belong in the template

This repo was generated from
[repo-template](https://github.com/meddimeister/repo-template) with copier
(`.copier-answers.yml` records the version). Anything that is not specific to
this project, for example:

- build setup: `.bazelrc`, `.bazelversion`, `MODULE.bazel` toolchains
- Bazel rules and tools under `tools/`
- the Python toolchain and its dependencies
- spec tooling and layout: `spec/conf.py` settings, `spec/_typst/`, diagram
  styles, the chapter skeleton
- the dev container
- this file

shall be **detected and proposed as a generic solution** for the template:

1. When a change (requested or your own) touches such a file, say so
   explicitly and explain what makes it generic.
2. Propose the generic version: free of project names and content,
   parameterized through copier answers where needed.
3. Ask before changing repo-template. Once the template has the change, bring
   it back here with `copier update` rather than diverging by hand.

Project-specific content (the spec's text and diagrams, project names,
experiments) stays in this repo.

## Orientation

- `bazel build //spec`: HTML spec, `bazel-bin/spec/spec/index.html`
- `bazel build //spec:pdf`: PDF spec, typeset with Typst
- `bazel test //...`: all checks, including the Python lock file
- Spec sources: `spec/chapters/*.rst`, diagrams in `spec/diagrams/*.puml`.
  Sphinx warnings fail the build.
