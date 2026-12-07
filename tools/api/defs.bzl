"""The template's API for the project: everything project files may load.

project.bzl and the project's own packages load template functionality from
here, and only from here (`bazel test //:docs.check` enforces it). The
template keeps this file stable across updates; everything else under tools/
is internal and may change.

  public(name, actual, command, doc, usage = "")
      A public target //:<name> (project.bzl). A public test named
      lint.<type> joins //:lint, a public run target named format.<type>
      joins //:format, and every public target joins //:ci.
  linter(name, srcs, check, fix = [], tools = {}, visibility = ["//:__pkg__"])
      The lint test <name> and, with fix, the formatter <name>.format of one
      file type, run like the template's own (tools/lint/defs.bzl).
  plantuml_diagram(name, srcs, includes = [], format = "svg")
      Renders a PlantUML file with the pinned PlantUML (tools/plantuml).
  TOOLS
      Labels of the pinned tools, for linter(tools = ...) and data
      dependencies: buildifier, ruff, shellcheck, shfmt, dprint (with the
      dprint_<type> plugins and dprint_config), yamllint, sphinx_lint,
      actionlint.

The repository rule behind file groups (workspace_sources) is in
//tools/api:repositories.bzl, for project.MODULE.bazel.
"""

load("//tools/lint:defs.bzl", _linter = "linter")
load("//tools/plantuml:defs.bzl", _plantuml_diagram = "plantuml_diagram")
load("//tools/public:defs.bzl", _public = "public")

public = _public
linter = _linter
plantuml_diagram = _plantuml_diagram

TOOLS = {
    "actionlint": Label("//tools/lint:actionlint"),
    "buildifier": Label("@buildifier_prebuilt//:buildifier"),
    "dprint": Label("//tools/lint:dprint"),
    "dprint_config": Label("//tools/lint:dprint.json"),
    "dprint_json": Label("@dprint_plugin_json//file"),
    "dprint_markdown": Label("@dprint_plugin_markdown//file"),
    "dprint_toml": Label("@dprint_plugin_toml//file"),
    "dprint_yaml": Label("@dprint_plugin_yaml//file"),
    "ruff": Label("//tools/lint:ruff"),
    "shellcheck": Label("//tools/lint:shellcheck"),
    "shfmt": Label("//tools/lint:shfmt"),
    "sphinx_lint": Label("//tools/lint:sphinx_lint"),
    "yamllint": Label("//tools/lint:yamllint"),
}
