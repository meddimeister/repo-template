"""The project's public targets.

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

load("//tools/docs:defs.bzl", "public")  # buildifier: disable=load

def project_public_targets():
    """Declares the project's public targets (called from the root BUILD.bazel)."""
    pass
