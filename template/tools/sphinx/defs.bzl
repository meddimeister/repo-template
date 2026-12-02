"""Bazel rule for building Sphinx (reStructuredText + PlantUML) documents.

Fully hermetic: Sphinx runs on the Bazel-managed Python with pinned packages,
PlantUML on the Bazel-managed JDK with a pinned jar.
"""

load("//tools/plantuml:defs.bzl", "PLANTUML_FLAGS")

def _sphinx_docs_impl(ctx):
    conf = ctx.file.conf
    out = ctx.actions.declare_directory(ctx.label.name)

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
"{sphinx}" {args} -D "plantuml=$plantuml" -d "$work/doctrees" "{srcdir}" "{out}"
rm -f "{out}/.buildinfo"   # contains a non-deterministic hash
""".format(
        sphinx = ctx.executable._sphinx_build.path,
        plantuml = ctx.executable._plantuml.path,
        plantuml_flags = " ".join(PLANTUML_FLAGS),
        args = " ".join(["'%s'" % a for a in args]),
        srcdir = conf.dirname,
        out = out.path,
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
    doc = "Renders a Sphinx project (rst + plantuml) into a directory.",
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
            values = ["html", "dirhtml", "singlehtml", "text", "man", "latex", "linkcheck"],
            doc = "Sphinx builder to use.",
        ),
        "warnings_as_errors": attr.bool(
            default = True,
            doc = "Fail the build on any Sphinx warning (broken refs, bad rst, ...).",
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
