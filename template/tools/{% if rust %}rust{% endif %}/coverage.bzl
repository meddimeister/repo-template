"""Branch coverage of the Rust tests, per test level (coverage.py).

rust_coverage builds the tests of every component and integration test once
more, with the pinned nightly toolchain and branch coverage instrumentation
(stable rustc cannot measure branches yet; DEC-RUST-BRANCH-COVERAGE), runs
them in actions and writes one coverage file per component and one for the
integration tests. The tests run in the action's sandbox, without network,
like any test.

A coverage run measures: it is not a build that must give the same result
twice. So it runs once for both builds of //:hermeticity, which still proves
that the report built from it is reproducible. A failing test fails the run.

Two actions per result:

  RustCoverage       runs every test and measures. Other working copies get
                     its result from the shared cache, like a passed test's.
  RustCoverageAgain  measures again what that result misses of the thresholds
                     (coverage_again.py); mostly nothing, then it runs no
                     test. Load can hide a branch from a run, so this step is
                     never shared: no threshold is missed because of a
                     measurement from another working copy.
"""

load("//tools/hermeticity:defs.bzl", "SECOND_BUILD_INPUTS", "SECOND_BUILD_SETTINGS", "leave_second_build")
load("//tools/platform:defs.bzl", "COVERAGE_FLAGS")
load(":defs.bzl", "RustCodeInfo")
load(":quality.bzl", "files_with_manifest")

_CHANNEL = "@rules_rust//rust/toolchain/channel"
_RUSTC_FLAGS = "@rules_rust//rust/settings:per_crate_rustc_flag"

def _coverage_transition_impl(settings, _attr):
    return leave_second_build(settings) | {
        _CHANNEL: "nightly",
        _RUSTC_FLAGS: COVERAGE_FLAGS,
    }

_coverage_transition = transition(
    implementation = _coverage_transition_impl,
    inputs = SECOND_BUILD_INPUTS,
    outputs = SECOND_BUILD_SETTINGS + [_CHANNEL, _RUSTC_FLAGS],
)

# Test runs of one action at the same time. They often wait, so an action asks
# Bazel for half as many cores.
_JOBS = 4

def _resources(_os, _inputs):
    return {"cpu": _JOBS // 2}

def _executable(target):
    return target[DefaultInfo].files_to_run

def _coverage_actions(ctx, out, measured, others, codes, unit_tests = None, component_tests = [], integration_tests = [], objects = []):
    """Measures into the file measured, and into out what counts."""
    toolchain = ctx.toolchains["@rules_rust//rust:toolchain_type"]
    args = ctx.actions.args()
    args.add("--profdata", toolchain.llvm_profdata)
    args.add("--cov", toolchain.llvm_cov)
    args.add_all(codes, before_each = "--code")
    tests = []
    if unit_tests:
        args.add("--unit-binary", _executable(unit_tests).executable)
        tests.append(unit_tests)
    for test in component_tests:
        args.add("--component-binary", _executable(test).executable)
        tests.append(test)
    for test in integration_tests:
        args.add("--integration-binary", _executable(test).executable)
        tests.append(test)
    for target in objects:
        args.add("--object", _executable(target).executable)
    for test in tests:
        # The environment the test runs with (test_env), measured alike.
        if RunEnvironmentInfo in test:
            environment = test[RunEnvironmentInfo].environment
            for key in sorted(environment):
                args.add("--env", "%s=%s=%s" % (_executable(test).executable.path, key, environment[key]))
    inputs = codes + [toolchain.llvm_profdata, toolchain.llvm_cov]
    tools = [_executable(t) for t in tests + objects]
    first = ctx.actions.args()
    first.add("--out", measured)
    first.add("--jobs", _JOBS)
    ctx.actions.run(
        executable = ctx.executable._coverage,
        arguments = [first, args],
        inputs = inputs,
        tools = tools,
        outputs = [measured],
        mnemonic = "RustCoverage",
        resource_set = _resources,
        progress_message = "Measuring the coverage of %s" % out.basename,
    )
    again = ctx.actions.args()
    again.add("--out", out)
    again.add("--measured", measured)
    again.add_all(others, before_each = "--other")
    again.add("--config", ctx.file.config)
    ctx.actions.run(
        executable = ctx.executable._coverage_again,
        arguments = [again, args],
        inputs = inputs + [measured, ctx.file.config] + others,
        tools = tools,
        outputs = [out],
        # What it measures again stays in the working copy that measured it,
        # out of the disk and remote cache.
        execution_requirements = {"no-cache": "1"},  # hermeticity: allow
        mnemonic = "RustCoverageAgain",
        progress_message = "Checking the coverage of %s" % out.basename,
    )

def _rust_coverage_impl(ctx):
    infos = [t[RustCodeInfo] for t in ctx.attr.targets]
    components = [i for i in infos if i.kind == "component"]
    integration = [i for i in infos if i.kind == "integration_test"]
    outputs = []

    def files(path):
        """The result that counts and the first measurement."""
        return (
            ctx.actions.declare_file("%s/%s.json" % (ctx.label.name, path)),
            ctx.actions.declare_file("%s.measured/%s.json" % (ctx.label.name, path)),
        )

    together = files("integration") if integration else None
    first = []
    for target, info in zip(ctx.attr.targets, infos):
        if info.kind != "component":
            continue
        out, measured = files("%s/%s" % (target.label.package, target.label.name.removesuffix(".info")))
        _coverage_actions(
            ctx,
            out,
            measured,
            [together[1]] if together else [],
            [info.code],
            unit_tests = info.unit_tests,
            component_tests = info.component_tests,
        )
        outputs.append(out)
        first.append(measured)
    if together:
        out, measured = together
        _coverage_actions(
            ctx,
            out,
            measured,
            first,
            [i.code for i in components + integration],
            integration_tests = [t for i in integration for t in i.integration_tests],
            objects = [p for i in components for p in i.programs],
        )
        outputs.append(out)
    return files_with_manifest(ctx, depset(outputs))

rust_coverage = rule(
    implementation = _rust_coverage_impl,
    doc = "Branch coverage per test level of Rust components and integration tests.",
    # The whole rule in the coverage configuration: the tests and the LLVM
    # tools that read their profiles come from the same nightly toolchain.
    cfg = _coverage_transition,
    attrs = {
        "config": attr.label(
            allow_single_file = True,
            doc = "The project's limits (project.rust.toml).",
            mandatory = True,
        ),
        "targets": attr.label_list(providers = [RustCodeInfo]),
        "_coverage": attr.label(
            default = Label("//tools/rust:coverage_runner"),
            executable = True,
            cfg = "exec",
        ),
        "_coverage_again": attr.label(
            default = Label("//tools/rust:coverage_again"),
            executable = True,
            cfg = "exec",
        ),
    },
    toolchains = ["@rules_rust//rust:toolchain_type"],
)
