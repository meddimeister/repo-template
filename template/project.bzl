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

Name a lint test lint.<type> and a formatter format.<type>: //:lint and
//:format then run them too. Template functionality (public(), linter(),
the pinned tools) is loaded from //tools/api, the template's stable API;
`bazel test //:docs.check` rejects loads of other template files.
"""

load("//tools/api:defs.bzl", "public")  # buildifier: disable=load

# Further inputs of the specification (labels), e.g. code shown with
# literalinclude; spec/BUILD.bazel adds them to the Sphinx build.
PROJECT_SPEC_SRCS = []

def project_public_targets():  # buildifier: disable=unnamed-macro
    """Declares the project's public targets (called from the root BUILD.bazel)."""
    pass
