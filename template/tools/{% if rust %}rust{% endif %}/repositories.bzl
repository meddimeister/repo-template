"""@rust_workspace: the Rust components and integration tests of the workspace.

The checks over all Rust code (tools/rust/BUILD.bazel) need every component
as a label, and a forgotten one would escape them. This repository rule reads
every BUILD file of the workspace (watched, so Bazel re-runs it whenever one
changes) and finds the calls of the template's Rust macros (//tools/api:rust.bzl):

  rust_component(name = "...", ...)
  rust_integration_test(name = "...", ...)

It writes @rust_workspace//:defs.bzl with COMPONENTS and INTEGRATION_TESTS,
the labels of their info targets (<name>.info), sorted. The name must be the
call's first keyword argument as a string literal (buildifier formats it so).
"""

load("//tools/sources:defs.bzl", "workspace_files")

_MACROS = {
    "rust_component": "COMPONENTS",
    "rust_integration_test": "INTEGRATION_TESTS",
}

def _names(content, macro):
    """The name = "..." of each call of macro in a BUILD file's content."""
    names = []
    for chunk in content.split(macro + "(")[1:]:
        head = chunk.lstrip()
        if not head.startswith("name"):
            continue
        rest = head[len("name"):].lstrip()
        if not rest.startswith("="):
            continue
        rest = rest[1:].lstrip()
        quote = rest[:1]
        if quote not in ("\"", "'"):
            continue
        end = rest.find(quote, 1)
        if end > 0:
            names.append(rest[1:end])
    return names

def _rust_workspace_impl(rctx):
    found = {variable: [] for variable in _MACROS.values()}
    for rel, path in workspace_files(rctx):
        if path.basename not in ("BUILD", "BUILD.bazel"):
            continue
        content = rctx.read(path, watch = "yes")
        if "//tools/api:rust.bzl" not in content:
            continue
        package = rel[:-len(path.basename)].rstrip("/")
        for macro, variable in _MACROS.items():
            for name in _names(content, macro):
                found[variable].append("@@//%s:%s.info" % (package, name))

    lines = ['"""The Rust components and integration tests of the workspace (generated)."""', ""]
    for variable in sorted(found):
        labels = sorted(found[variable])
        lines.append("%s = [%s]" % (variable, "".join(["\n    %r," % label for label in labels]) + ("\n" if labels else "")))
        lines.append("")
    rctx.file("defs.bzl", "\n".join(lines))
    rctx.file("BUILD.bazel", 'exports_files(["defs.bzl"])\n')

rust_workspace = repository_rule(
    implementation = _rust_workspace_impl,
    doc = "Finds the Rust components and integration tests of the workspace (@rust_workspace//:defs.bzl).",
)
