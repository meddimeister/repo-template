"""Bazel rule for rendering standalone PlantUML diagrams.

Uses the hermetic //tools/plantuml binary (pinned jar on a Bazel-managed JDK).
Layout uses PlantUML's built-in Smetana engine, so Graphviz is not needed.
"""

load("//tools/hermeticity:defs.bzl", "BUILD_MARK_ATTRS", "build_mark")

PlantumlInfo = provider(
    doc = "The rendered diagrams of a plantuml_diagram target.",
    fields = {"rendered": "list of structs: src (the .puml File), out (the picture), format"},
)

# Flags every PlantUML invocation in this repo uses.
PLANTUML_FLAGS = ["-Playout=smetana", "-failfast2"]

def _plantuml_diagram_impl(ctx):
    rendered = []
    for src in ctx.files.srcs:
        name = src.basename[:-len("." + src.extension)]
        out = ctx.actions.declare_file("%s/%s.%s" % (ctx.label.name, name, ctx.attr.format))
        rendered.append(struct(src = src, out = out, format = ctx.attr.format))
        args = ctx.actions.args()
        args.add("--plantuml", ctx.executable._plantuml)
        args.add("--font", ctx.files._fonts[0])
        args.add("--src", src)
        args.add("--out", out)
        args.add("--")
        args.add_all(PLANTUML_FLAGS)
        args.add("-t" + ctx.attr.format)
        ctx.actions.run(
            executable = ctx.executable._render,
            arguments = [args],
            inputs = depset([src], transitive = [depset(ctx.files.includes), depset(ctx.files._fonts)]),
            outputs = [out],
            tools = [ctx.attr._plantuml[DefaultInfo].files_to_run],
            env = build_mark(ctx),
            mnemonic = "PlantUML",
            progress_message = "Rendering %{input}",
        )
    return [
        DefaultInfo(files = depset([r.out for r in rendered])),
        PlantumlInfo(rendered = rendered),
    ]

plantuml_diagram = rule(
    implementation = _plantuml_diagram_impl,
    doc = "Renders each .puml file in srcs (one diagram per file) to <name>/<file>.<format>.",
    attrs = BUILD_MARK_ATTRS | {
        "srcs": attr.label_list(allow_files = [".puml", ".plantuml"], mandatory = True),
        "includes": attr.label_list(
            allow_files = True,
            doc = "Files pulled in via !include (shared styles etc.).",
        ),
        "format": attr.string(default = "svg", values = ["svg", "png"]),
        "_fonts": attr.label(default = "@dejavu_fonts//:sans", allow_files = True),
        "_plantuml": attr.label(
            default = "//tools/plantuml",
            executable = True,
            cfg = "exec",
        ),
        "_render": attr.label(
            default = "//tools/plantuml:render",
            executable = True,
            cfg = "exec",
        ),
    },
)
