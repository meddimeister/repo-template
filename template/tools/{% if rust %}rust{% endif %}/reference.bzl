"""One API reference over all Rust components (reference.py)."""

load("//tools/hermeticity:defs.bzl", "BUILD_MARK_ATTRS", "build_mark")

_RustdocInfo = provider(
    doc = "The rustdoc command of one component.",
    fields = {
        "command": "File: the command and its environment, as JSON",
        "inputs": "depset of File: what the command reads",
    },
)

def _rustdoc_command_impl(target, ctx):
    for action in target.actions:
        if action.mnemonic == "Rustdoc":
            command = ctx.actions.declare_file(target.label.name + ".command.json")
            ctx.actions.write(command, json.encode({"argv": action.argv, "env": action.env}))
            return [_RustdocInfo(command = command, inputs = action.inputs)]
    fail("%s documents no crate" % target.label)

_rustdoc_command = aspect(
    implementation = _rustdoc_command_impl,
    doc = "The command a rust_doc target runs, to run it into a shared directory.",
)

def _rust_reference_impl(ctx):
    out = ctx.actions.declare_directory(ctx.label.name)
    docs = [target[_RustdocInfo] for target in ctx.attr.docs]
    commands = [doc.command for doc in docs]
    args = ctx.actions.args()
    args.add("--out", out.path)
    args.add_all(commands)
    ctx.actions.run(
        executable = ctx.executable._reference,
        arguments = [args],
        inputs = depset(commands, transitive = [doc.inputs for doc in docs]),
        outputs = [out],
        env = build_mark(ctx),
        mnemonic = "RustReference",
        progress_message = "Documenting every Rust component",
    )
    return [DefaultInfo(files = depset([out]))]

rust_reference = rule(
    implementation = _rust_reference_impl,
    doc = "The API documentation of all components, linked and searched as one.",
    attrs = BUILD_MARK_ATTRS | {
        "docs": attr.label_list(aspects = [_rustdoc_command]),
        "_reference": attr.label(default = Label("//tools/rust:reference_bin"), executable = True, cfg = "exec"),
    },
)
