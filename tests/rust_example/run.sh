#!/usr/bin/env bash
# Tests the Rust quality process (REQ-RUST-*) on a rendered example:
#
#   1. render the template without Rust, then switch Rust on with
#      `copier update --data rust=true` (REQ-RUST-OPT-IN: possible later);
#   2. apply the fixture: a component with two units, a program, tests at all
#      four levels, its design items, safety and cybersecurity analysis;
#      run //:ci, which includes //:rust.quality, and build //:rust.report;
#   3. break the example once per check (a test without trace tag, an open
#      failure mode, a missing attack vector category, a function above the
#      complexity limit, an untested function) and check that each fails.
#
# Usage: tests/rust_example/run.sh <work directory>
# Runs from the template repository's root, at its committed HEAD. Needs
# Bazelisk as `bazel`, git and network access (Bazel downloads).

set -euo pipefail

template_repo="$(git rev-parse --show-toplevel)"
fixture="$template_repo/tests/rust_example/fixture"
work="$(mkdir -p "$1" && cd "$1" && pwd)"
upstream="$work/upstream"
example="$work/example"

step() { printf '\n=== %s\n' "$*"; }
fail() { echo "FAIL: $*" >&2; exit 1; }
git_ci() { git -c user.name=ci -c user.email=ci@example.invalid "$@"; }

step "Clone the template (HEAD) as upstream"
rm -rf "$upstream" "$example"
git clone -q "$template_repo" "$upstream"

step "Render the example without Rust"
(cd "$template_repo" && bazel run //:copier -- copy --defaults --vcs-ref HEAD \
  --data project_name=rust-example "$upstream" "$example")
cd "$example"
[ ! -e tools/rust ] || fail "tools/rust exists without the answer rust"
git init -q && git add -A && git_ci commit -qm "Render from the template"

step "Switch Rust on"
# With the template repository's copier: a Bazel run in the example would
# leave its MODULE.bazel.lock behind, and copier refuses a dirty repository.
(cd "$template_repo" && bazel run //:copier -- update --defaults --vcs-ref HEAD \
  --data rust=true "$example")
[ -e tools/rust ] && [ -e project.rust.toml ] || fail "the update did not add the Rust quality process"
git add -A && git_ci commit -qm "Switch the Rust quality process on"

step "Apply the fixture: a component traced, analyzed and tested"
cp -R "$fixture/." "$example/"
sed -i 's|^   chapters/design$|   chapters/design\n   chapters/software|' spec/index.rst
git add -A && git_ci commit -qm "Add a Rust component"
bazel test //:ci
bazel build //:rust.report
grep -q '"outcome": "ok"' bazel-bin/tools/rust/report/model.json || fail "the model has no test outcomes"

expect_failure() {
  local check="$1"
  if bazel test "//tools/rust:$check" >/dev/null 2>&1; then
    fail "//tools/rust:$check accepts: $2"
  fi
  echo "ok: //tools/rust:$check rejects $2"
  git checkout -q -- .
}

step "Break the example once per check"
sed -i 's|/// Verifies: UNIT-DEMO-PARSER, CTRL-DEMO-INPUT|/// Checks parsing.|' demo/src/parser.rs
expect_failure trace "a test without a Verifies tag"
sed -i '/^   :argument: One comparison/,+1d' spec/chapters/software.rst
expect_failure safety "a failure mode without mitigation or argument"
sed -i 's|^   :category: repudiation$|   :category: spoofing|' spec/chapters/software.rst
expect_failure security "a component without a repudiation threat"
cat >>demo/src/limit.rs <<'RUST'

/// Too many decisions for one function.
#[must_use]
pub fn class(v: u32) -> u8 {
    match v {
        1 => 1, 2 => 2, 3 => 3, 4 => 4, 5 => 5, 6 => 6,
        7 => 7, 8 => 8, 9 => 9, 10 => 10, _ => 0,
    }
}
RUST
expect_failure complexity "a function above the complexity limit"
cat >>demo/src/limit.rs <<'RUST'

/// Never tested.
#[must_use]
pub fn untested(v: u32) -> bool {
    v > 3
}
RUST
expect_failure coverage "a function no unit test calls"

echo
echo "The Rust quality process works and its checks reject what they should."
