#!/usr/bin/env bash
# Tests the Rust quality process (REQ-RUST-*) on a rendered example:
#
#   1. render the template without Rust, then switch Rust on with
#      `copier update --data rust=true` (REQ-RUST-OPT-IN: possible later);
#   2. apply the fixture: a component with three units, a program, a
#      WebAssembly build of its library, tests at all four levels, its
#      design items, safety and cybersecurity analysis;
#      run //:ci, which includes //:rust.quality, and build //:rust.report;
#   3. simulate a template update that changes the Rust tooling and the
#      template's copies of the Rust project files; check that the tooling
#      changes arrive, the project files stay as they were and //:ci passes;
#   4. break the example once per check (a test without trace tag, an open
#      failure mode, a missing attack vector category, a function above the
#      complexity limit, an untested function, an offered function only its
#      unit tests call, an unwrap) and check that each
#      fails; then put the component in development and check that the same
#      faults are reported but do not fail;
#   5. check that coverage is measured once, for the report and its second
#      build in //:hermeticity, and that a failing and a hanging test fail
#      the coverage run with their name and output, also in development;
#   6. plant a library that differs on every build and check that the double
#      build finds it, also when both builds come from the shared cache;
#   7. check that a second working copy builds nothing slow again, and that a
#      step which opts out of the cache is rejected (ground rule 5).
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
  --data rust=true --data 'rust_targets=["wasm32-wasip2"]' "$example")
[ -e tools/rust ] && [ -e project.rust.toml ] || fail "the update did not add the Rust quality process"
git add -A && git_ci commit -qm "Switch the Rust quality process on"

step "Apply the fixture: a component traced, analyzed and tested"
cp -R "$fixture/." "$example/"
sed -i 's|^   chapters/design$|   chapters/design\n   chapters/software|' spec/index.rst
git add -A && git_ci commit -qm "Add a Rust component"
bazel test //:ci
bazel build //:rust.report
grep -q '"outcome": "ok"' bazel-bin/tools/rust/report/model.json || fail "the model has no test outcomes"
bazel build //demo:demo.wasm
module="$(bazel cquery --output=files //demo:demo.wasm 2>/dev/null)"
[ "$(od -An -c -N4 "$module" | tr -d ' ')" = '\0asm' ] || fail "the shared library was not built as WebAssembly"

step "Simulate a template update of the Rust tooling"
git add -A && git_ci commit -qm "Lock file of the first build" || true
marker="changed upstream by tests/rust_example"
project_files=(project.rust.toml third_party/rust_project/Cargo.toml third_party/rust_project/Cargo.lock)
mkdir -p "$work/before"
for f in "${project_files[@]}"; do cp "$f" "$work/before/$(basename "$f")"; done
(
  cd "$upstream"
  rust_tools='template/tools/{% if rust %}rust{% endif %}'
  echo "# $marker" >>"$rust_tools/clippy.toml"
  echo "# $marker" >>'template/{% if rust %}project.rust.toml{% endif %}'
  echo "# $marker" >>'template/third_party/{% if rust %}rust_project{% endif %}/Cargo.toml'
  git_ci commit -qam "Template change to the Rust tooling and project files"
)
(cd "$template_repo" && bazel run //:copier -- update --defaults --vcs-ref HEAD "$example")
grep -q "$marker" tools/rust/clippy.toml || fail "the Rust tooling did not receive the template change"
for f in "${project_files[@]}"; do
  cmp -s "$work/before/$(basename "$f")" "$f" || fail "the update changed the project-owned $f"
done
if grep -rl --exclude-dir=.git --exclude-dir='bazel-*' '^<<<<<<<' .; then
  fail "the update left conflict markers"
fi
git add -A && git_ci commit -qm "Update from the template"
bazel test //:ci

expect_failure() {
  local check="$1"
  if bazel test "//tools/rust:$check" >/dev/null 2>&1; then
    fail "//tools/rust:$check accepts: $2"
  fi
  echo "ok: //tools/rust:$check rejects $2"
  git checkout -q -- .
}

step "An allowance wrapped over lines is read"
cat >>demo/src/limit.rs <<'RUST'

/// The first value, or zero.
#[expect(
    clippy::indexing_slicing,
    reason = "CTRL-DEMO-INPUT: a reason rustfmt wrapped onto its own line"
)]
#[must_use]
pub fn head(values: &[u32]) -> u32 {
    if values.is_empty() { 0 } else { values[0] }
}
RUST
bazel test //tools/rust:trace >/dev/null 2>&1 || fail "//tools/rust:trace rejects a wrapped #[expect]"
echo "ok: a wrapped #[expect] is read"
git checkout -q -- .

step "Break the example once per check"
sed -i 's|/// Verifies: UNIT-DEMO-PARSER, CTRL-DEMO-INPUT|/// Checks parsing.|' demo/src/parser.rs
expect_failure trace "a test without a Verifies tag"
sed -i 's|/// Verifies: UNIT-DEMO-NORMALIZE|/// Verifies: CTRL-DEMO-INPUT|' demo/src/parser.rs
expect_failure trace "a unit test that does not name its unit"
sed -i '/^\/\/! Unit: UNIT-DEMO-PARSER$/d' demo/src/parser.rs
expect_failure trace "a function no Unit comment assigns to a unit"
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
sed -i 's|^#\[cfg(test)\]$|/// The tighter of two bounds.\n#[must_use]\npub fn tighter(a: u32, b: u32) -> u32 {\n    a.min(b)\n}\n\n#[cfg(test)]|' demo/src/limit.rs
sed -i 's|^    fn bounds() {$|    fn bounds() {\n        assert_eq!(super::tighter(1, 2), 1);|' demo/src/limit.rs
expect_failure coverage "an offered function no component or integration test calls"
cat >>demo/src/limit.rs <<'RUST'

/// The first value; panics on none.
#[must_use]
pub fn first(values: &[u32]) -> u32 {
    *values.first().unwrap()
}
RUST
expect_failure clippy "an unwrap in production code"

step "A component in development: measured and reported, not failing"
sed -i 's|^level = "production"$|level = "development"|' demo/quality.toml
cat >>demo/src/limit.rs <<'RUST'

/// The first value; panics on none.
#[must_use]
pub fn first(values: &[u32]) -> u32 {
    *values.first().unwrap()
}

/// Never tested.
#[must_use]
pub fn untested(v: u32) -> bool {
    v > 3
}
RUST
bazel test //tools/rust:quality >/dev/null 2>&1 || fail "//:rust.quality fails on a component in development"
clippy_output="$(bazel test //tools/rust:clippy --test_output=all 2>&1)"
grep -q "^DEV .*unwrap" <<<"$clippy_output" ||
  fail "the clippy check does not report the development component's finding"
echo "ok: a component in development passes and its findings are reported"
git checkout -q -- .

step "Coverage is measured once, for both builds of the report"
# The actions that measure, as //:hermeticity (which builds the report twice)
# and //:rust.report need them: one per component, one for the integration tests.
runs="$(bazel aquery 'mnemonic("^RustCoverage$", deps(//tools/hermeticity:reproducible + //tools/rust:report))' \
  2>/dev/null | grep -c '^action ')"
[ "$runs" = 2 ] || fail "coverage is measured by $runs actions, not by 2"
reports="$(bazel aquery 'mnemonic("RustReport", deps(//tools/hermeticity:reproducible))' 2>/dev/null |
  grep -c '^action ')"
[ "$reports" = 2 ] || fail "//:hermeticity builds the report $reports times, not twice"
echo "ok: the report is built twice from one measurement"

step "A failing or hanging test fails the coverage run, also in development"
coverage_fails_with() {
  local output expected
  sed -i 's|^level = "production"$|level = "development"|' demo/quality.toml
  if output="$(bazel test //tools/rust:coverage 2>&1)"; then
    fail "the coverage run accepts $1"
  fi
  for expected in "${@:2}"; do
    grep -qF "$expected" <<<"$output" || fail "the coverage run does not say '$expected' for $1:
$output"
  done
  echo "ok: the coverage run rejects $1"
  git checkout -q -- .
}
sed -i 's|^    fn bounds() {$|    fn bounds() {\n        assert_eq!(1, 2, "broken on purpose");|' demo/src/limit.rs
coverage_fails_with "a failing test" "limit::tests::bounds" "broken on purpose"
sed -i 's|^TEST_LIMIT = .*|TEST_LIMIT = 3|' tools/rust/coverage.py
sed -i 's|^    fn bounds() {$|    fn bounds() {\n        std::thread::sleep(std::time::Duration::from_secs(600));|' demo/src/limit.rs
coverage_fails_with "a hanging test" "test limit::tests::bounds ran longer than 3 s"

step "The double build finds a difference, also from a full cache"
mkdir planted
cat >planted/BUILD.bazel <<'BAZEL'
load("@rules_rust//cargo:defs.bzl", "cargo_build_script")
load("@rules_rust//rust:defs.bzl", "rust_library")
load("//tools/hermeticity:defs.bzl", "reproducibility_report")

cargo_build_script(
    name = "time",
    srcs = ["build.rs"],
    edition = "2024",
)

rust_library(
    name = "planted",
    srcs = ["lib.rs"],
    edition = "2024",
    deps = [":time"],
)

reproducibility_report(
    name = "report",
    targets = [":planted"],
)
BAZEL
cat >planted/build.rs <<'RUST'
fn main() {
    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap();
    let out = std::env::var("OUT_DIR").unwrap();
    std::fs::write(format!("{out}/time.txt"), format!("{}", now.as_nanos())).unwrap();
}
RUST
echo 'pub static BUILT: &str = include_str!(concat!(env!("OUT_DIR"), "/time.txt"));' >planted/lib.rs
for cache in "a first run" "a full cache"; do
  bazel build //planted:report
  [ -s bazel-bin/planted/report.txt ] || fail "the double build misses a difference after $cache"
  grep -q "libplanted.*differs" bazel-bin/planted/report.txt || fail "the report does not name the library"
  grep -q "time.txt.*build script" bazel-bin/planted/report.txt || fail "the report does not name the build script"
  echo "ok: the double build finds the difference after $cache"
  bazel clean
done
rm -rf planted

step "A second working copy reuses what the first one built"
bazel test //:ci
second="$work/a-second-working-copy"
rm -rf "$second"
git clone -q "$example" "$second"
(cd "$second" && bazel test //:ci --execution_log_json_file="$work/second.json")
# The steps that ran rather than came from the cache, by kind.
ran="$(awk -F'"' '/^  "mnemonic":/ {m = $4} /^  "runner":/ {if ($4 != "disk cache hit") print m}' "$work/second.json" |
  sort | uniq -c)"
echo "$ran"
grep -q '"runner": "disk cache hit"' "$work/second.json" || fail "the second copy took nothing from the cache"
if grep -E ' (CargoBuildScriptRun|Clippy|PlantUML|RustCodeModel|RustCoverage|RustReference|RustReferenceIndex|Rustc|Rustdoc|SphinxBuild|TestRunner)$' <<<"$ran"; then
  fail "the second working copy repeats slow steps (ground rule 5)"
fi
rm -f "$work/second.json"
echo "ok: nothing slow ran again"

step "A target that opts out of the cache is rejected"
printf 'filegroup(\n    name = "uncached",\n    tags = ["no-cache"],\n)\n' >>demo/BUILD.bazel
if output="$(bazel test //tools/hermeticity:sources 2>&1)"; then
  fail "//tools/hermeticity:sources accepts a target without a cache"
fi
grep -q "runs again although nothing it reads changed" <<<"$output" || fail "unexpected: $output"
echo "ok: a target without a cache is rejected"
git checkout -q -- .

echo
echo "The Rust quality process works and its checks reject what they should."
