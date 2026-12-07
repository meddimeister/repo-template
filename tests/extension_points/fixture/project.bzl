"""The project's public targets and further specification inputs.

This file belongs to the project: the template creates it once and never
changes it again. The root BUILD.bazel (the template's) calls
project_public_targets(), so every public() declared here becomes
//:<name>, like the template's own public targets. Run `bazel run //:docs`
after a change; README.md, CLAUDE.md and the spec then list it.

Example:

    public(
        name = "compile",
        actual = "//compiler:main",   # a private target, visible to //:__pkg__
        command = "run",
        doc = "Compiles a process model",
        usage = "-- <model.yaml>",
    )
"""

load("//tools/api:defs.bzl", "public")  # buildifier: disable=load

# Further inputs of the specification (labels), e.g. code shown with
# literalinclude; spec/BUILD.bazel adds them to the Sphinx build.
PROJECT_SPEC_SRCS = ["//hello:hello.py"]

def project_public_targets():  # buildifier: disable=unnamed-macro
    """Declares the project's public targets (called from the root BUILD.bazel)."""
    public(
        name = "hello",
        actual = "//hello",
        command = "run",
        doc = "Says hello (example project target)",
    )
    public(
        name = "hello.test",
        actual = "//hello:hello_test",
        command = "test",
        doc = "Tests hello",
    )
    public(
        name = "lint.greeting",
        actual = "//greeting",
        command = "test",
        doc = "Every .greeting file is one capitalized sentence (example project linter)",
    )
    public(
        name = "format.greeting",
        actual = "//greeting:greeting.format",
        command = "run",
        doc = "Fixes every .greeting file (example project formatter)",
    )
