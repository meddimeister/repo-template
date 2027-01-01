"""Bazel rule for building Sphinx (reStructuredText + PlantUML) documents.

Hermetic: Sphinx runs on the Bazel-managed Python with pinned packages,
PlantUML on the Bazel-managed JDK with a pinned jar; sphinx_build.py does
the rest (scratch directories, collecting the output) without a shell.
"""

load("//tools/hermeticity:defs.bzl", "BUILD_MARK_ATTRS", "build_mark")
load("//tools/plantuml:defs.bzl", "PLANTUML_FLAGS", "PlantumlInfo")

# Builders that produce a single file rather than a directory: builder ->
# extension of that file. "needs" (sphinx-needs) writes needs.json.
_SINGLE_FILE_BUILDERS = {"typstpdf": "pdf", "needs": "json"}

def _sphinx_docs_impl(ctx):
    conf = ctx.file.conf
    args = ctx.actions.args()
    args.add("--plantuml", ctx.executable._plantuml)
    args.add("--plantuml-font", ctx.files._fonts[0])
    args.add_all(PLANTUML_FLAGS, format_each = "--plantuml-flag=%s")
    diagrams = [
        r
        for target in ctx.attr.diagrams
        for r in target[PlantumlInfo].rendered
        if r.format == "svg"
    ]
    for r in diagrams:
        args.add_all("--diagram", [r.src, r.out])

    ext = _SINGLE_FILE_BUILDERS.get(ctx.attr.builder)
    outputs, groups = [], {}
    if ext:
        out = ctx.actions.declare_file(ctx.attr.out or ctx.label.name + "." + ext)
        args.add("--out", out)
        args.add("--single", ext)
    else:
        out = ctx.actions.declare_directory(ctx.label.name)
        args.add("--out", out.path)
        args.add("--dir")
    outputs.append(out)
    if ctx.attr.needs_json:
        if ext:
            fail("needs_json is for directory builders; use builder = \"needs\"")
        needs = ctx.actions.declare_file(ctx.label.name + ".needs.json")
        args.add("--needs-json", needs)
        outputs.append(needs)
        groups["needs_json"] = depset([needs])

    args.add("--")
    args.add_all(["-b", ctx.attr.builder, "-q", "-E"])  # -E: always read all sources
    if ctx.attr.warnings_as_errors:
        args.add_all(["-W", "--keep-going"])
    options = dict(ctx.attr.options)
    if ctx.attr.needs_json:
        options["needs_build_json"] = "1"
    for k, v in options.items():
        args.add("-D", "%s=%s" % (k, ctx.expand_location(v, ctx.attr.srcs)))
    args.add(conf.dirname)

    ctx.actions.run(
        executable = ctx.executable._sphinx_build,
        arguments = [args],
        inputs = ctx.files.srcs + [conf] + ctx.files._fonts + [r.out for r in diagrams],
        outputs = outputs,
        tools = [ctx.attr._plantuml[DefaultInfo].files_to_run],
        env = build_mark(ctx),
        mnemonic = "SphinxBuild",
        progress_message = "Building Sphinx %s docs %%{label}" % ctx.attr.builder,
    )
    return [DefaultInfo(files = depset([out])), OutputGroupInfo(**groups)]

sphinx_docs = rule(
    implementation = _sphinx_docs_impl,
    doc = "Renders a Sphinx project (rst + plantuml) into a directory, or a PDF for builder 'typstpdf'.",
    attrs = BUILD_MARK_ATTRS | {
        "conf": attr.label(
            allow_single_file = ["conf.py"],
            mandatory = True,
            doc = "The Sphinx conf.py; its directory is the source root.",
        ),
        "srcs": attr.label_list(
            allow_files = True,
            doc = "All documents, diagrams, images and static files.",
        ),
        "diagrams": attr.label_list(
            providers = [PlantumlInfo],
            doc = "plantuml_diagram targets that render diagrams of srcs to SVG. Sphinx uses their pictures and " +
                  "starts PlantUML only for the others.",
        ),
        "builder": attr.string(
            default = "html",
            values = ["html", "dirhtml", "singlehtml", "text", "man", "latex", "linkcheck", "typstpdf", "needs"],
            doc = "Sphinx builder to use. 'typstpdf' yields a single <name>.pdf, 'needs' (sphinx-needs) a single <name>.json.",
        ),
        "warnings_as_errors": attr.bool(
            default = True,
            doc = "Fail the build on any Sphinx warning (broken refs, bad rst, ...).",
        ),
        "out": attr.string(
            doc = "Output file name for the single-file builders (default: <name>.pdf or <name>.json).",
        ),
        "options": attr.string_dict(
            doc = "Extra conf.py overrides, passed as `-D key=value`; $(execpath) of srcs is expanded.",
        ),
        "needs_json": attr.bool(
            doc = "Also write sphinx-needs' needs.json, as <name>.needs.json in the output group needs_json (directory builders).",
        ),
        "_sphinx_build": attr.label(
            default = "//tools/sphinx:sphinx_build",
            executable = True,
            cfg = "exec",
        ),
        "_fonts": attr.label(default = "@dejavu_fonts//:sans", allow_files = True),
        "_plantuml": attr.label(
            default = "//tools/plantuml",
            executable = True,
            cfg = "exec",
        ),
    },
)
