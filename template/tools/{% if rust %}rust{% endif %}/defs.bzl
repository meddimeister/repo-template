"""Rust components and integration tests, built for the Rust quality process.

The project declares its Rust code only with these macros (loaded from
//tools/api:rust.bzl); @rust_workspace finds every call, so the checks behind
//:rust.quality cover all of it.

  rust_component(name, design, ...)
      One component: one crate, the library <name>, with its units (one per
      source file), unit and multi-unit tests (<name>.unit_tests), component
      tests (<name>.component_test.<file>, one per tests/*.rs), its API
      documentation (<name>.doc), the clippy run (<name>.clippy), its code
      model (<name>.code) and all of them for the checks (<name>.info). With program, also the program <name>.program.
  rust_integration_test(name, srcs, deps, ...)
      An integration test over several components or a program.

Every target gets the rule set for safe Rust (lints.bzl).
"""

load("@rules_rust//rust:defs.bzl", "rust_binary", "rust_clippy_aspect", "rust_doc", "rust_library", "rust_shared_library", "rust_test")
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
        "program": "Target or None: the component's program",
    },
)

# --- clippy with the rule set ----------------------------------------------------

def _clippy_transition_impl(_settings, _attr):
    return {
        "@rules_rust//rust/settings:clippy_flags": CLIPPY_LINTS,
        "@rules_rust//rust/settings:clippy.toml": str(Label("//tools/rust:clippy.toml")),
    }

_clippy_transition = transition(
    implementation = _clippy_transition_impl,
    inputs = [],
    outputs = [
        "@rules_rust//rust/settings:clippy_flags",
        "@rules_rust//rust/settings:clippy.toml",
    ],
)

def _rust_clippy_checks_impl(ctx):
    files = [t[OutputGroupInfo].clippy_checks for t in ctx.attr.targets if hasattr(t[OutputGroupInfo], "clippy_checks")]
    return [DefaultInfo(files = depset(transitive = files))]

_rust_clippy_checks = rule(
    implementation = _rust_clippy_checks_impl,
    doc = "Runs clippy with the rule set (lints.bzl, clippy.toml) on Rust targets; fails on a finding.",
    attrs = {
        "targets": attr.label_list(aspects = [rust_clippy_aspect], cfg = _clippy_transition),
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
    if ctx.file.crate_root:
        args.add("--root", ctx.file.crate_root)
    args.add_all(ctx.files.srcs, before_each = "--unit")
    args.add_all(ctx.files.program, before_each = "--program")
    args.add_all(ctx.files.component_test_srcs, before_each = "--component-test")
    args.add_all(ctx.files.integration_test_srcs, before_each = "--integration-test")
    ctx.actions.run(
        executable = ctx.executable._extract,
        arguments = [args],
        inputs = ctx.files.srcs + ctx.files.program + ctx.files.component_test_srcs + ctx.files.integration_test_srcs,
        outputs = [code],
        mnemonic = "RustCodeModel",
        progress_message = "Reading the Rust code of %{label}",
    )
    return [DefaultInfo(files = depset([code]))]

_code_model = rule(
    implementation = _code_model_impl,
    doc = "The code model of a component or integration test (extract.py), read from its sources only.",
    attrs = {
        "component_test_srcs": attr.label_list(allow_files = [".rs"]),
        "crate_name": attr.string(),
        "crate_root": attr.label(allow_single_file = [".rs"]),
        "design": attr.string(),
        "integration_test_srcs": attr.label_list(allow_files = [".rs"]),
        "kind": attr.string(mandatory = True, values = ["component", "integration_test"]),
        "program": attr.label_list(allow_files = [".rs"]),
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
        program = ctx.attr.program_binary[0] if ctx.attr.program_binary else None,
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
        program = None,
        shared = False,
        data = [],
        compile_data = [],
        visibility = None):
    """One component: a crate with its units, tests at three levels and API docs.

    Args:
      name: the library target; the crate is named after it.
      design: the component's design item in the specification (COMP-...).
      srcs: the crate's source files, one unit each; default src/**/*.rs
        (without program). Files under src/multi_unit_tests/ hold
        multi-unit tests (#[cfg(test)] mod multi_unit_tests; in the crate root).
      crate_root: the crate root file.
      crate_name: the crate's name; default name, with - as _.
      deps: crates the library uses.
      proc_macro_deps: procedural macro crates the library uses.
      component_tests: the component test files, one test binary each;
        default tests/*.rs. They see the public API only.
      test_deps: further crates the component tests use.
      program: optional main file of a program built from the component
        (<name>.program); it stays within the low complexity limit and is
        verified by integration tests.
      shared: also build the library as a shared library (<name>.shared,
        a cdylib), e.g. a module loaded at runtime; with platform_files
        (//tools/api:defs.bzl) for another platform such as WebAssembly. It
        is the same code as the library, so the same checks cover it.
      data: runtime files of the library and its tests.
      compile_data: files the code includes at compile time.
      visibility: of the library and the program.
    """
    if srcs == None:
        srcs = native.glob(["src/**/*.rs"], exclude = [program] if program else [])
    if component_tests == None:
        component_tests = native.glob(["tests/*.rs"], allow_empty = True)
    crate_name = crate_name or _crate(name)
    rust_library(
        name = name,
        srcs = srcs,
        crate_name = crate_name,
        crate_root = crate_root,
        compile_data = compile_data,
        data = data,
        proc_macro_deps = proc_macro_deps,
        rustc_flags = RUSTC_LINTS,
        visibility = visibility,
        deps = deps,
    )
    if shared:
        rust_shared_library(
            name = name + ".shared",
            srcs = srcs,
            crate_name = crate_name,
            crate_root = crate_root,
            compile_data = compile_data,
            data = data,
            proc_macro_deps = proc_macro_deps,
            rustc_flags = RUSTC_LINTS,
            visibility = visibility,
            deps = deps,
        )
    rust_test(
        name = name + ".unit_tests",
        size = "small",
        crate = ":" + name,
        rustc_flags = RUSTC_LINTS,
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
            rustc_flags = RUSTC_LINTS,
            deps = [":" + name] + test_deps,
        )
        tests.append(":" + test)
    binary = []
    if program:
        rust_binary(
            name = name + ".program",
            srcs = [program],
            crate_root = program,
            crate_name = crate_name + "_program",
            data = data,
            rustc_flags = RUSTC_LINTS,
            visibility = visibility,
            deps = [":" + name],
        )
        binary = [":" + name + ".program"]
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
        targets = [":" + name, ":" + name + ".unit_tests"] + tests + binary,
    )
    _code_model(
        name = name + ".code",
        kind = "component",
        crate_name = crate_name,
        crate_root = crate_root,
        design = design,
        srcs = srcs,
        program = [program] if program else [],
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
        program_binary = binary,
        clippy = ":" + name + ".clippy",
        visibility = [Label("//tools/rust:__pkg__")],
    )

def rust_integration_test(name, srcs, deps = [], data = [], size = "medium"):
    """An integration test: several components, or a program, together.

    Args:
      name: the test target.
      srcs: the test files; the first is the crate root.
      deps: the components and crates it uses.
      data: runtime files, e.g. a component's program.
      size: the test size.
    """
    rust_test(
        name = name,
        size = size,
        srcs = srcs,
        crate_name = _crate(name),
        crate_root = srcs[0],
        data = data,
        rustc_flags = RUSTC_LINTS,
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
