# repo-template

A [copier](https://copier.readthedocs.io) template. The generated project
lives in `template/` (files ending in `.jinja` are rendered, the rest copied
verbatim); questions are in `copier.yml`. `template/CLAUDE.md.jinja` holds the
ground rules every generated repo inherits; they apply here too:

- **All builds MUST be hermetic** (see `template/CLAUDE.md.jinja` for what that
  means in practice).
- **Keep the template generic.** No project names or content; anything that
  varies per project is a copier question.
- **Keep `.github/` in sync.** Root `.github/` (except `workflows/template.yml`)
  is a verbatim copy of `template/.github/`; change both together. CI fails
  otherwise.
- **Keep the docs in sync.** The spec's "Repository" chapter
  (`template/spec/repository/`), `template/CLAUDE.md.jinja` and
  `template/README.md.jinja` describe the generated repository; update them
  with every structural change.

## Testing a change

Commit first (copier renders the committed state with `--vcs-ref HEAD`), then
render and build:

```sh
copier copy --vcs-ref HEAD --defaults --data project_name=try-it . /tmp/try-it
cd /tmp/try-it && bazel build //... && bazel test //...
```

CI (`.github/workflows/template.yml`) runs the same check on every push to
`main`. To change Python dependencies, edit
`template/third_party/python/requirements.in`, run
`bazel run //third_party/python:requirements.update` in a rendered copy and
copy the new `requirements_lock.txt` back into `template/`.
