"""Bazel rule for rendering standalone PlantUML diagrams.

Uses the hermetic //tools/plantuml binary (pinned jar on a Bazel-managed JDK).
Layout uses PlantUML's built-in Smetana engine, so Graphviz is not needed.
"""

# Flags every PlantUML invocation in this repo uses.
PLANTUML_FLAGS = ["-Playout=smetana", "-failfast2"]

def _plantuml_diagram_impl(ctx):
    outs = []
    for src in ctx.files.srcs:
        name = src.basename[:-len("." + src.extension)]
        out = ctx.actions.declare_file("%s/%s.%s" % (ctx.label.name, name, ctx.attr.format))
        outs.append(out)
        ctx.actions.run_shell(
            inputs = [src] + ctx.files.includes,
            outputs = [out],
            tools = [ctx.attr._plantuml[DefaultInfo].files_to_run],
            command = """
set -euo pipefail
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export HOME="$work"
# Render into a scratch dir so !include paths stay relative to the diagram.
"{plantuml}" {flags} -t{fmt} -o "$work/out" "{src}"
mv "$work"/out/*.{fmt} "{out}"
""".format(
                plantuml = ctx.executable._plantuml.path,
                flags = " ".join(PLANTUML_FLAGS),
                fmt = ctx.attr.format,
                src = src.path,
                out = out.path,
            ),
            mnemonic = "PlantUML",
            progress_message = "Rendering %s" % src.short_path,
        )
    return [DefaultInfo(files = depset(outs))]

plantuml_diagram = rule(
    implementation = _plantuml_diagram_impl,
    doc = "Renders each .puml file in srcs (one diagram per file) to <name>/<file>.<format>.",
    attrs = {
        "srcs": attr.label_list(allow_files = [".puml", ".plantuml"], mandatory = True),
        "includes": attr.label_list(
            allow_files = True,
            doc = "Files pulled in via !include (shared styles etc.).",
        ),
        "format": attr.string(default = "svg", values = ["svg", "png"]),
        "_plantuml": attr.label(
            default = "//tools/plantuml",
            executable = True,
            cfg = "exec",
        ),
    },
)
