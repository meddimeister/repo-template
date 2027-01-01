"""One API reference over all Rust components (reference.py).

Each component is documented by an action of its own, so a change documents
only the components it reaches; a last action puts them together.
"""

load("//tools/hermeticity:defs.bzl", "BUILD_MARK_ATTRS", "build_mark")

_RustdocInfo = provider(
    doc = "The rustdoc command of one component.",
    fields = {
        "crate": "the component's crate name",
        "command": "File: the command and its environment, as JSON",
        "inputs": "depset of File: what the command reads",
    },
)

_RUST = "@rules_rust//rust:toolchain_type"
_CRATE_NAME = "--crate-name="

def _rustdoc_command_impl(target, ctx):
    for action in target.actions:
        if action.mnemonic == "Rustdoc":
            command = ctx.actions.declare_file(target.label.name + ".command.json")
            ctx.actions.write(command, json.encode({"argv": action.argv, "env": action.env}))
            crate = [a for a in action.argv if a.startswith(_CRATE_NAME)][0].removeprefix(_CRATE_NAME)
            return [_RustdocInfo(crate = crate, command = command, inputs = action.inputs)]
    fail("%s documents no crate" % target.label)

_rustdoc_command = aspect(
    implementation = _rustdoc_command_impl,
    doc = "The command a rust_doc target runs, to run it for the shared reference.",
)

def _document(ctx, doc, crates):
    """Documents one component: its command, its pages, and its part of what all pages share."""
    pages = ctx.actions.declare_directory("%s.crates/%s" % (ctx.label.name, doc.crate))
    meta = ctx.actions.declare_directory("%s.meta/%s" % (ctx.label.name, doc.crate))
    args = ctx.actions.args()
    args.add("crate")
    args.add("--command", doc.command)
    args.add("--out", pages.path)
    args.add("--meta", meta.path)
    args.add_all(crates, before_each = "--component")
    ctx.actions.run(
        executable = ctx.executable._reference,
        arguments = [args],
        inputs = depset([doc.command], transitive = [doc.inputs]),
        outputs = [pages, meta],
        env = build_mark(ctx),
        mnemonic = "RustReference",
        progress_message = "Documenting the Rust component %s" % doc.crate,
    )
    return [doc.command, pages, meta]

def _rust_reference_impl(ctx):
    rust = ctx.toolchains[_RUST]
    docs = {target[_RustdocInfo].crate: target[_RustdocInfo] for target in ctx.attr.docs}
    crates = sorted(docs)
    parts = [_document(ctx, docs[crate], crates) for crate in crates]
    out = ctx.actions.declare_directory(ctx.label.name)
    args = ctx.actions.args()
    args.add("index")
    args.add("--rustdoc", rust.rust_doc)
    args.add("--out", out.path)
    for part in parts:
        args.add_all("--part", part, expand_directories = False)
    ctx.actions.run(
        executable = ctx.executable._reference,
        arguments = [args],
        inputs = depset([f for part in parts for f in part], transitive = [rust.all_files]),
        outputs = [out],
        env = build_mark(ctx),
        mnemonic = "RustReferenceIndex",
        progress_message = "Linking the documentation of every Rust component",
    )
    return [DefaultInfo(files = depset([out]))]

rust_reference = rule(
    implementation = _rust_reference_impl,
    doc = "The API documentation of all components, linked and searched as one.",
    attrs = BUILD_MARK_ATTRS | {
        "docs": attr.label_list(aspects = [_rustdoc_command]),
        "_reference": attr.label(default = Label("//tools/rust:reference_bin"), executable = True, cfg = "exec"),
    },
    toolchains = [_RUST],
)
