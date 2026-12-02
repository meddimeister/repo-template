"""Bazel rule for building Sphinx (reStructuredText + PlantUML) documents.

Fully hermetic: Sphinx runs on the Bazel-managed Python with pinned packages,
PlantUML on the Bazel-managed JDK with a pinned jar.
"""

load("//tools/plantuml:defs.bzl", "PLANTUML_FLAGS")

# Builders that produce a single PDF rather than a directory.
_PDF_BUILDERS = ["typstpdf"]

def _sphinx_docs_impl(ctx):
    conf = ctx.file.conf
    if ctx.attr.builder in _PDF_BUILDERS:
        # The builder writes <name>.pdf next to its .typ sources; build into
        # a temp dir and keep just the PDF.
        out = ctx.actions.declare_file(ctx.attr.out or ctx.label.name + ".pdf")

        # Keep the builder's chatter out of the build log unless it fails.
        build_dir = '"$work/out" > "$work/stdout" || { cat "$work/stdout"; exit 1; }'
        collect = 'pdfs=("$work"/out/*.pdf); [ "${#pdfs[@]}" -eq 1 ] || { echo "expected one PDF, got: ${pdfs[*]}" >&2; exit 1; }; cp "${pdfs[0]}" "%s"' % out.path
    else:
        out = ctx.actions.declare_directory(ctx.label.name)
        build_dir = '"%s"' % out.path
        collect = 'rm -f "%s/.buildinfo"   # contains a non-deterministic hash' % out.path

    args = [
        "-b",
        ctx.attr.builder,
        "-q",
        "-E",  # always read all sources: the action is hermetic anyway
    ]
    if ctx.attr.warnings_as_errors:
        args += ["-W", "--keep-going"]
    for k, v in ctx.attr.options.items():
        args += ["-D", "%s=%s" % (k, v)]

    command = """
set -euo pipefail
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export HOME="$work/home"
mkdir -p "$HOME"
# sphinxcontrib-plantuml shells out to this command. Clear the Python
# launcher's runfiles variables so the Java launcher finds its own runfiles.
plantuml="env -u RUNFILES_DIR -u RUNFILES_MANIFEST_FILE -u JAVA_RUNFILES $PWD/{plantuml} {plantuml_flags}"
"{sphinx}" {args} -D "plantuml=$plantuml" -d "$work/doctrees" "{srcdir}" {build_dir}
{collect}
""".format(
        sphinx = ctx.executable._sphinx_build.path,
        plantuml = ctx.executable._plantuml.path,
        plantuml_flags = " ".join(PLANTUML_FLAGS),
        args = " ".join(["'%s'" % a for a in args]),
        srcdir = conf.dirname,
        build_dir = build_dir,
        collect = collect,
    )

    ctx.actions.run_shell(
        inputs = ctx.files.srcs + [conf],
        outputs = [out],
        tools = [
            ctx.attr._sphinx_build[DefaultInfo].files_to_run,
            ctx.attr._plantuml[DefaultInfo].files_to_run,
        ],
        command = command,
        mnemonic = "SphinxBuild",
        progress_message = "Building Sphinx %s docs %%{label}" % ctx.attr.builder,
    )

    return [DefaultInfo(files = depset([out]))]

sphinx_docs = rule(
    implementation = _sphinx_docs_impl,
    doc = "Renders a Sphinx project (rst + plantuml) into a directory, or a PDF for builder 'typstpdf'.",
    attrs = {
        "conf": attr.label(
            allow_single_file = ["conf.py"],
            mandatory = True,
            doc = "The Sphinx conf.py; its directory is the source root.",
        ),
        "srcs": attr.label_list(
            allow_files = True,
            doc = "All documents, diagrams, images and static files.",
        ),
        "builder": attr.string(
            default = "html",
            values = ["html", "dirhtml", "singlehtml", "text", "man", "latex", "linkcheck", "typstpdf"],
            doc = "Sphinx builder to use. 'typstpdf' yields a single <name>.pdf.",
        ),
        "warnings_as_errors": attr.bool(
            default = True,
            doc = "Fail the build on any Sphinx warning (broken refs, bad rst, ...).",
        ),
        "out": attr.string(
            doc = "Output file name for the PDF builders (default: <name>.pdf).",
        ),
        "options": attr.string_dict(
            doc = "Extra conf.py overrides, passed as `-D key=value`.",
        ),
        "_sphinx_build": attr.label(
            default = "//tools/sphinx:sphinx_build",
            executable = True,
            cfg = "exec",
        ),
        "_plantuml": attr.label(
            default = "//tools/plantuml",
            executable = True,
            cfg = "exec",
        ),
    },
)
