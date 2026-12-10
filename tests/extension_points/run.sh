#!/usr/bin/env bash
# Tests the project extension points (REQ-UPD-EXTENSION-POINTS) on a rendered example:
#
#   1. render the template into a fresh repository;
#   2. apply the fixture: a project package with a Python package from
#      @project_pypi, public targets in project.bzl (so //:ci covers them), a
#      module dependency, a Bazel flag, a spec input, and a project linter and
#      formatter for its own file type (//:lint.greeting, //:format.greeting,
#      through the template's API in tools/api); run //:ci, //:lint, //:format;
#   3. simulate a template update that changes the files holding the hooks
#      (BUILD.bazel, MODULE.bazel, .bazelrc) and the template's copies of the
#      project files, and update the example to it;
#   4. check that the template changes arrived, the project files are
#      unchanged, nothing conflicts, and //:ci still passes.
#
# Usage: tests/extension_points/run.sh <work directory>
# Runs from the template repository's root, at its committed HEAD. Needs
# Bazelisk as `bazel`, git and network access (Bazel downloads).

set -euo pipefail

template_repo="$(git rev-parse --show-toplevel)"
fixture="$template_repo/tests/extension_points/fixture"
work="$(mkdir -p "$1" && cd "$1" && pwd)"
upstream="$work/upstream"
example="$work/example"
marker="changed upstream by tests/extension_points"
project_files=(
  project.bzl
  project.MODULE.bazel
  project.bazelrc
  third_party/python_project/requirements.in
  third_party/python_project/requirements_lock.txt
)

step() { printf '\n=== %s\n' "$*"; }
fail() { echo "FAIL: $*" >&2; exit 1; }
git_ci() { git -c user.name=ci -c user.email=ci@example.invalid "$@"; }

step "Clone the template (HEAD) as upstream"
rm -rf "$upstream" "$example"
git clone -q "$template_repo" "$upstream"

step "Render the example"
(cd "$template_repo" && bazel run //:copier -- copy --defaults --vcs-ref HEAD \
  --data project_name=extension-example "$upstream" "$example")
cd "$example"
git init -q && git add -A && git_ci commit -qm "Render from the template"

step "Apply the fixture: every extension point in use"
cp -R "$fixture/." "$example/"
bazel run //:docs
git add -A && git_ci commit -qm "Use every extension point"
bazel test //:ci
bazel query 'tests(//:ci.all)' | grep -qx '//hello:hello_test' \
  || fail "//:ci does not run the project's public test"
bazel run //:hello
bazel query 'tests(//:lint.all)' | grep -qx '//greeting:greeting' \
  || fail "//:lint does not run the project's linter"
echo "hello  from a project file" > greeting/new.greeting
bazel test //:lint.greeting && fail "//:lint.greeting accepts a bad file"
bazel run //:format
[ "$(cat greeting/new.greeting)" = "Hello from a project file." ] \
  || fail "//:format did not run the project's formatter"
rm greeting/new.greeting

step "Simulate a template update"
(
  cd "$upstream"
  sed -i "1i # $marker" template/BUILD.bazel.jinja template/.bazelrc.jinja
  echo "# $marker" >> template/MODULE.bazel.jinja
  echo "# $marker" >> template/project.bzl
  echo "# $marker" >> template/project.MODULE.bazel
  echo "# $marker" >> template/project.bazelrc
  echo "# $marker" >> template/third_party/python_project/requirements.in
  git_ci commit -qam "Template change touching the hooks and the project files"
)
bazel run //:copier -- update --defaults --vcs-ref HEAD

step "Check the result"
for f in BUILD.bazel MODULE.bazel .bazelrc; do
  grep -q "$marker" "$f" || fail "$f did not receive the template change"
done
for f in "${project_files[@]}"; do
  cmp -s "$fixture/$f" "$f" || fail "the update changed the project-owned $f"
done
if grep -rl --exclude-dir=.git --exclude-dir='bazel-*' '^<<<<<<<' .; then
  fail "the update left conflict markers"
fi
bazel run //:docs
bazel test //:ci

echo
echo "PASS: extension points survive a template update"
