"""Rules over all Rust components and integration tests (tools/rust/BUILD.bazel)."""

load(":defs.bzl", "RustCodeInfo")

RustFilesInfo = provider(
    doc = "Files of all Rust targets, for actions (the manifest is for tests).",
    fields = {"files": "depset of File"},
)

def files_with_manifest(ctx, files):
    """Providers for files: DefaultInfo with a manifest of their runfiles paths.

    A test reads the manifest ($(rootpath)) and finds the files in its
    runfiles; $(rootpaths) would fail when there are none.
    """
    manifest = ctx.actions.declare_file(ctx.label.name + ".manifest")
    ctx.actions.write(manifest, "".join([f.short_path + "\n" for f in files.to_list()]))
    return [
        DefaultInfo(files = depset([manifest]), runfiles = ctx.runfiles(transitive_files = files)),
        RustFilesInfo(files = files),
    ]

def _rust_quality_files_impl(ctx):
    files = []
    for target in ctx.attr.targets:
        value = getattr(target[RustCodeInfo], ctx.attr.field)
        files.append(value if type(value) == "depset" else depset([value]))
    return files_with_manifest(ctx, depset(transitive = files))

rust_quality_files = rule(
    implementation = _rust_quality_files_impl,
    doc = "One kind of file (code models, clippy runs) of every target.",
    attrs = {
        "field": attr.string(mandatory = True, values = ["code", "clippy"]),
        "targets": attr.label_list(providers = [RustCodeInfo]),
    },
)

def _rust_code_needs_impl(ctx):
    out = ctx.actions.declare_file(ctx.label.name + ".json")
    codes = ctx.files.codes
    args = ctx.actions.args()
    args.add("--out", out)
    args.add_all(codes)
    ctx.actions.run(
        executable = ctx.executable._needs,
        arguments = [args],
        inputs = codes,
        outputs = [out],
        mnemonic = "RustCodeNeeds",
        progress_message = "Writing the needs of the Rust code",
    )
    return [DefaultInfo(files = depset([out]))]

rust_code_needs = rule(
    implementation = _rust_code_needs_impl,
    doc = "The needs of the Rust code (needs.py), for the specification.",
    attrs = {
        "codes": attr.label_list(allow_files = [".json"]),
        "_needs": attr.label(default = Label("//tools/rust:needs"), executable = True, cfg = "exec"),
    },
)

def _rust_report_impl(ctx):
    model = ctx.actions.declare_file(ctx.label.name + "/model.json")
    html = ctx.actions.declare_file(ctx.label.name + "/report.html")
    args = ctx.actions.args()
    args.add("--needs", ctx.file.needs)
    args.add("--config", ctx.file.config)
    args.add("--model", model)
    args.add("--html", html)
    code = ctx.attr.code[RustFilesInfo].files.to_list()
    coverage = ctx.attr.coverage[RustFilesInfo].files.to_list()
    clippy = ctx.attr.clippy[RustFilesInfo].files.to_list()
    args.add_all("--code", code)
    args.add_all("--coverage", coverage)
    args.add_all("--clippy", clippy)
    ctx.actions.run(
        executable = ctx.executable._report,
        arguments = [args],
        inputs = [ctx.file.needs, ctx.file.config] + code + coverage + clippy,
        outputs = [model, html],
        mnemonic = "RustReport",
        progress_message = "Writing the Rust quality report",
    )
    return [DefaultInfo(files = depset([html, model]))]

rust_report = rule(
    implementation = _rust_report_impl,
    doc = "The quality report (report.html) and the model it shows (model.json).",
    attrs = {
        "clippy": attr.label(mandatory = True, providers = [RustFilesInfo]),
        "code": attr.label(mandatory = True, providers = [RustFilesInfo]),
        "config": attr.label(allow_single_file = True, mandatory = True),
        "coverage": attr.label(mandatory = True, providers = [RustFilesInfo]),
        "needs": attr.label(allow_single_file = True, mandatory = True),
        "_report": attr.label(default = Label("//tools/rust:report_bin"), executable = True, cfg = "exec"),
    },
)
