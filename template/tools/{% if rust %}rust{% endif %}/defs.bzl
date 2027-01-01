"""Rust components and integration tests, built for the Rust quality process.

The project declares its Rust code only with these macros (loaded from
//tools/api:rust.bzl); @rust_workspace finds every call, so the checks behind
//:rust.quality cover all of it.

  rust_component(name, design, ...)
      One component: one crate, the library <name>, with its units (named
      by Unit comments), unit and multi-unit tests (<name>.unit_tests),
      component tests (<name>.component_test.<file>, one per tests/*.rs),
      its API documentation (<name>.doc), the clippy run (<name>.clippy),
      its code model (<name>.code) and all of them for the checks
      (<name>.info). With program, also the program <name>.program; with
      programs, <name>.<key> for each.
  rust_integration_test(name, srcs, deps, ...)
      An integration test over several components or a program.

The quality level of a component or integration test is in the file
quality.toml of its package (level = "development", "production" or
"test-support"): in development the checks measure and report, in production
they also fail; a crate only tests use (test-support) is held to what test
code is.
Building, the tests, the API documentation and formatting fail at every level.

clippy runs with the rule set (lints.bzl) at every level; its findings go to
the clippy check (check.py), which applies the level.
"""

load("@rules_cc//cc:find_cc_toolchain.bzl", "use_cc_toolchain")
load("@rules_rust//rust:defs.bzl", "rust_binary", "rust_clippy_action", "rust_doc", "rust_library", "rust_shared_library", "rust_test")
load("//tools/hermeticity:defs.bzl", "BUILD_MARK_ATTRS", "build_mark")
load(":lints.bzl", "CLIPPY_LINTS", "RUSTC_LINTS")

RustCodeInfo = provider(
    doc = "A Rust component or integration test, for the checks over all Rust code.",
    fields = {
        "kind": "\"component\" or \"integration_test\"",
        "code": "File: the code model (extract.py)",
        "clippy": "depset of File: the clippy run's success markers",
        "unit_tests": "Target or None: the test binary of the unit and multi-unit tests",
        "component_tests": "list of Target: the component test binaries",
        "integration_tests": "list of Target: the integration test binary",
        "programs": "list of Target: the component's programs",
    },
)

# --- clippy with the rule set ----------------------------------------------------

RustClippyInfo = provider(
    doc = "The findings of clippy on one Rust target.",
    fields = {"findings": "File: clippy's output, one line per finding"},
)

# The rule set is part of this aspect rather than a flag set in a transition:
# in a configuration of its own, clippy's run would compile every crate it
# depends on once more. clippy's output is captured (one line per finding)
# instead of failing the build, so the clippy check can apply the component's
# quality level.
def _rust_clippy_aspect_impl(target, ctx):
    crate_info = rust_clippy_action.get_clippy_ready_crate_info(target, ctx)
    if not crate_info:
        fail("%s has no crate clippy could check" % target.label)
    findings = ctx.actions.declare_file(ctx.label.name + ".clippy.out", sibling = crate_info.output)
    rust_clippy_action.action(
        ctx = ctx,
        clippy_executable = ctx.toolchains["@rules_rust//rust:toolchain_type"].clippy_driver,
        process_wrapper = ctx.executable._process_wrapper,
        crate_info = crate_info,
        config = ctx.file._config,
        output = findings,
        cap_at_warnings = True,
        extra_clippy_flags = RUSTC_LINTS + CLIPPY_LINTS,
        error_format = "short",
    )
    return [RustClippyInfo(findings = findings)]

_rust_clippy_aspect = aspect(
    implementation = _rust_clippy_aspect_impl,
    doc = "Runs clippy with the rule set (lints.bzl, clippy.toml) on a Rust target.",
    attrs = {
        "_config": attr.label(default = Label("//tools/rust:clippy.toml"), allow_single_file = True),
        # The flags every compilation of the target gets, for the same run.
        "_extra_rustc_flag": attr.label(default = Label("@rules_rust//rust/settings:extra_rustc_flag")),
        "_per_crate_rustc_flag": attr.label(default = Label("@rules_rust//rust/settings:per_crate_rustc_flag")),
        "_process_wrapper": attr.label(
            default = Label("@rules_rust//util/process_wrapper"),
            executable = True,
            cfg = "exec",
        ),
    },
    fragments = ["cpp"],
    provides = [RustClippyInfo],
    toolchains = ["@rules_rust//rust:toolchain_type"] + use_cc_toolchain(mandatory = False),
)

def _rust_clippy_checks_impl(ctx):
    return [DefaultInfo(files = depset([t[RustClippyInfo].findings for t in ctx.attr.targets]))]

_rust_clippy_checks = rule(
    implementation = _rust_clippy_checks_impl,
    doc = "Runs clippy with the rule set (lints.bzl, clippy.toml) on Rust targets; its output is the findings.",
    attrs = {
        "targets": attr.label_list(aspects = [_rust_clippy_aspect]),
    },
)

# --- The code model ----------------------------------------------------------------

def _code_model_impl(ctx):
    code = ctx.actions.declare_file(ctx.label.name + ".json")
    args = ctx.actions.args()
    args.add("--out", code)
    args.add("--label", "//%s:%s" % (ctx.label.package, ctx.label.name.removesuffix(".code")))
    args.add("--kind", ctx.attr.kind)
    args.add("--crate", ctx.attr.crate_name)
    args.add("--design", ctx.attr.design)
    args.add("--quality", ctx.file.quality)
    if ctx.file.crate_root:
        args.add("--root", ctx.file.crate_root)
    args.add_all(ctx.files.srcs, before_each = "--unit")
    args.add_all(ctx.files.program, before_each = "--program")
    args.add_all(ctx.files.component_test_srcs, before_each = "--component-test")
    args.add_all(ctx.files.integration_test_srcs, before_each = "--integration-test")
    ctx.actions.run(
        executable = ctx.executable._extract,
        arguments = [args],
        inputs = ctx.files.srcs + ctx.files.program + ctx.files.component_test_srcs + ctx.files.integration_test_srcs + [ctx.file.quality],
        outputs = [code],
        env = build_mark(ctx),
        mnemonic = "RustCodeModel",
        progress_message = "Reading the Rust code of %{label}",
    )
    return [DefaultInfo(files = depset([code]))]

_code_model = rule(
    implementation = _code_model_impl,
    doc = "The code model of a component or integration test (extract.py), read from its sources only.",
    attrs = BUILD_MARK_ATTRS | {
        "component_test_srcs": attr.label_list(allow_files = [".rs"]),
        "crate_name": attr.string(),
        "crate_root": attr.label(allow_single_file = [".rs"]),
        "design": attr.string(),
        "integration_test_srcs": attr.label_list(allow_files = [".rs"]),
        "kind": attr.string(mandatory = True, values = ["component", "integration_test"]),
        "program": attr.label_list(allow_files = [".rs"]),
        "quality": attr.label(allow_single_file = [".toml"], mandatory = True),
        "srcs": attr.label_list(allow_files = [".rs"]),
        "_extract": attr.label(
            default = Label("//tools/rust:extract"),
            executable = True,
            cfg = "exec",
        ),
    },
)

def _code_info_impl(ctx):
    return [RustCodeInfo(
        kind = ctx.attr.kind,
        code = ctx.file.code,
        clippy = ctx.attr.clippy[DefaultInfo].files,
        unit_tests = ctx.attr.unit_tests[0] if ctx.attr.unit_tests else None,
        component_tests = ctx.attr.component_tests,
        integration_tests = ctx.attr.integration_tests,
        programs = ctx.attr.program_binary,
    )]

_code_info = rule(
    implementation = _code_info_impl,
    doc = "A component or integration test with its code model and targets, for the checks.",
    attrs = {
        "clippy": attr.label(mandatory = True),
        "code": attr.label(allow_single_file = True, mandatory = True),
        "component_tests": attr.label_list(),
        "integration_tests": attr.label_list(),
        "kind": attr.string(mandatory = True, values = ["component", "integration_test"]),
        "program_binary": attr.label_list(),
        "unit_tests": attr.label_list(),
    },
)

def _crate(name):
    """A valid crate name from a target name."""
    return name.replace("-", "_").replace(".", "_")

# --- The macros ------------------------------------------------------------------------

def rust_component(
        name,
        design,
        srcs = None,
        crate_root = "src/lib.rs",
        crate_name = None,
        deps = [],
        proc_macro_deps = [],
        component_tests = None,
        test_deps = [],
        test_env = {},
        program = None,
        programs = {},
        shared = False,
        data = [],
        compile_data = [],
        rustc_env = {},
        quality = "quality.toml",
        visibility = None):
    """One component: a crate with its units, tests at three levels and API docs.

    Args:
      name: the library target; the crate is named after it.
      design: the component's design item in the specification (COMP-...).
      srcs: the crate's source files, split into units by Unit comments;
        default src/**/*.rs (without the programs' main files). Files under
        src/multi_unit_tests/ hold multi-unit tests
        (#[cfg(test)] mod multi_unit_tests; in the crate root).
      crate_root: the crate root file.
      crate_name: the crate's name; default name, with - as _.
      deps: crates the library uses.
      proc_macro_deps: procedural macro crates the library uses.
      component_tests: the component test files, one test binary each;
        default tests/*.rs. They see the public API only.
      test_deps: further crates the tests use, unit and component tests
        alike, such as tempfile; they stay out of the library.
      test_env: environment of the unit and component tests (with
        $(rootpath ...) of data).
      program: optional main file of a program built from the component
        (<name>.program); it stays within the low complexity limit and is
        verified by integration tests.
      programs: further programs, {key: {"main": file, "data": [...],
        "env": {...}}}, each built as <name>.<key>; several may share a
        main file and differ in data and environment.
      shared: also build the library as a shared library (<name>.shared,
        a cdylib), e.g. a module loaded at runtime; with platform_files
        (//tools/api:defs.bzl) for another platform such as WebAssembly. It
        is the same code as the library, so the same checks cover it.
      data: runtime files of the library and its tests.
      compile_data: files the code includes at compile time.
      rustc_env: environment at compile time (env!), e.g. the path of a
        file in compile_data ($(execpath ...)) to include_bytes!.
      quality: the component's quality level file (level = "development"
        or "production"); default quality.toml in the package.
      visibility: of the library and the programs.
    """
    all_programs = dict(programs)
    if program:
        all_programs["program"] = {"main": program}
    mains = sorted({p["main"]: True for p in all_programs.values()}.keys())
    if srcs == None:
        srcs = native.glob(["src/**/*.rs"], exclude = mains)
    if component_tests == None:
        component_tests = native.glob(["tests/*.rs"], allow_empty = True)
    crate_name = crate_name or _crate(name)
    library = dict(
        srcs = srcs,
        crate_name = crate_name,
        crate_root = crate_root,
        compile_data = compile_data,
        data = data,
        proc_macro_deps = proc_macro_deps,
        rustc_env = rustc_env,
        visibility = visibility,
        deps = deps,
    )
    rust_library(name = name, **library)
    if shared:
        rust_shared_library(name = name + ".shared", **library)
    rust_test(
        name = name + ".unit_tests",
        size = "small",
        crate = ":" + name,
        data = data,
        env = test_env,
        deps = test_deps,
    )
    tests = []
    for src in component_tests:
        stem = src.split("/")[-1].removesuffix(".rs")
        test = "%s.component_test.%s" % (name, stem)
        rust_test(
            name = test,
            size = "small",
            srcs = [src],
            crate_name = _crate("%s_component_test_%s" % (crate_name, stem)),
            crate_root = src,
            data = data,
            env = test_env,
            deps = [":" + name] + test_deps,
        )
        tests.append(":" + test)
    binaries, linted, linted_mains = [], [], {}
    for key, spec in sorted(all_programs.items()):
        binary = "%s.%s" % (name, key)
        if spec["main"] not in linted_mains:
            linted_mains[spec["main"]] = True
            linted.append(":" + binary)
        rust_binary(
            name = binary,
            srcs = [spec["main"]],
            crate_root = spec["main"],
            crate_name = _crate("%s_%s" % (crate_name, key)),
            data = data + spec.get("data", []),
            env = spec.get("env", {}),
            visibility = visibility,
            deps = [":" + name],
        )
        binaries.append(":" + binary)
    native.test_suite(
        name = name + ".tests",
        tests = [":" + name + ".unit_tests"] + tests,
        visibility = [Label("//tools/rust:__pkg__")],
    )
    rust_doc(
        name = name + ".doc",
        crate = ":" + name,
        rustdoc_flags = [
            "--document-private-items",
            "-Dwarnings",
        ],
        visibility = [Label("//tools/rust:__pkg__")],
    )
    _rust_clippy_checks(
        name = name + ".clippy",
        testonly = True,
        targets = [":" + name, ":" + name + ".unit_tests"] + tests + linted,
    )
    _code_model(
        name = name + ".code",
        kind = "component",
        crate_name = crate_name,
        crate_root = crate_root,
        design = design,
        quality = quality,
        srcs = srcs,
        program = mains,
        component_test_srcs = component_tests,
        visibility = [Label("//tools/rust:__pkg__")],
    )
    _code_info(
        name = name + ".info",
        testonly = True,
        kind = "component",
        code = ":" + name + ".code",
        unit_tests = [":" + name + ".unit_tests"],
        component_tests = tests,
        program_binary = binaries,
        clippy = ":" + name + ".clippy",
        visibility = [Label("//tools/rust:__pkg__")],
    )

def rust_integration_test(name, srcs, deps = [], data = [], env = {}, size = "medium", quality = "quality.toml"):
    """An integration test: several components, or a program, together.

    Args:
      name: the test target.
      srcs: the test files; the first is the crate root.
      deps: the components and crates it uses.
      data: runtime files, e.g. a component's program.
      env: environment of the test (with $(rootpath ...) of data).
      size: the test size.
      quality: the quality level file; default quality.toml in the package.
    """
    rust_test(
        name = name,
        size = size,
        srcs = srcs,
        crate_name = _crate(name),
        crate_root = srcs[0],
        data = data,
        env = env,
        visibility = [Label("//tools/rust:__pkg__")],
        deps = deps,
    )
    _rust_clippy_checks(
        name = name + ".clippy",
        testonly = True,
        targets = [":" + name],
    )
    _code_model(
        name = name + ".code",
        kind = "integration_test",
        integration_test_srcs = srcs,
        quality = quality,
        visibility = [Label("//tools/rust:__pkg__")],
    )
    _code_info(
        name = name + ".info",
        testonly = True,
        kind = "integration_test",
        code = ":" + name + ".code",
        integration_tests = [":" + name],
        clippy = ":" + name + ".clippy",
        visibility = [Label("//tools/rust:__pkg__")],
    )
