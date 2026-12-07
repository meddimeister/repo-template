"""linter(): one kind of file, one test that checks it, one binary that fixes it.

Every linter is declared the same way and runs through lint.py, the
template's in tools/lint/BUILD.bazel and the project's in its own packages
(loaded from //tools/api:defs.bzl):

  //<package>:<type>          test, public as //:lint.<type>
  //<package>:<type>.format   binary (if it can fix), public as //:format.<type>

Both read their settings (tools, commands, files) from <type>.lint.json, so
they need no command-line arguments: //:format runs every formatter as is.
"""

load("@bazel_skylib//rules:write_file.bzl", "write_file")
load("@rules_python//python:py_binary.bzl", "py_binary")
load("@rules_python//python:py_test.bzl", "py_test")

_PLATFORMS = ["linux_x86_64", "linux_arm64", "macos_x86_64", "macos_arm64"]

def platform_tools(names):  # buildifier: disable=unnamed-macro
    """Declares the config_settings and, per tool, an alias to the host's binary.

    Args:
      names: {alias name: label pattern with %s for the platform}, e.g.
        {"ruff": "@ruff_%s//:ruff"}, the repositories in MODULE.bazel.
    """
    for platform in _PLATFORMS:
        os, cpu = platform.split("_", 1)
        native.config_setting(
            name = platform,
            constraint_values = [
                "@platforms//os:" + os,
                "@platforms//cpu:" + cpu,
            ],
        )
    for name, pattern in names.items():
        native.alias(
            name = name,
            actual = select({":" + p: pattern % p for p in _PLATFORMS}),
            visibility = ["//visibility:public"],  # TOOLS in //tools/api:defs.bzl
        )

def _rlocationpath(ctx, file):
    if file.short_path.startswith("../"):
        return file.short_path[len("../"):]
    return ctx.workspace_name + "/" + file.short_path

def _lint_settings_impl(ctx):
    tools, runfiles = {}, []
    for target, name in ctx.attr.tools.items():
        executable = target[DefaultInfo].files_to_run.executable
        files = target[DefaultInfo].files.to_list()
        if not executable and len(files) != 1:
            fail("tool %s: %s is neither executable nor one file" % (name, target.label))
        tools[name] = _rlocationpath(ctx, executable or files[0])
        runfiles.append(target[DefaultInfo].default_runfiles)
    srcs = ctx.files.srcs
    settings = ctx.actions.declare_file(ctx.label.name + ".lint.json")
    ctx.actions.write(settings, json.encode_indent(struct(
        name = ctx.attr.type,
        tools = tools,
        check = ctx.attr.check,
        fix = ctx.attr.fix,
        files = [_rlocationpath(ctx, f) for f in srcs],
    )))
    files = depset([settings], transitive = [t[DefaultInfo].files for t in ctx.attr.tools])
    return [DefaultInfo(
        files = depset([settings]),
        runfiles = ctx.runfiles(transitive_files = depset(srcs, transitive = [files])).merge_all(runfiles),
    )]

_lint_settings = rule(
    implementation = _lint_settings_impl,
    doc = "The settings of one linter, for lint.py: <name>.lint.json and its runfiles.",
    attrs = {
        "check": attr.string_list(),
        "fix": attr.string_list(),
        "srcs": attr.label(allow_files = True),
        "tools": attr.label_keyed_string_dict(allow_files = True, cfg = "target"),
        "type": attr.string(),
    },
)

def linter(name, srcs, check, fix = [], tools = {}, visibility = ["//:__pkg__"]):
    """Declares the lint test of one file type and, with fix, its formatter.

    Args:
      name: the file type, e.g. "python".
      srcs: the files: a filegroup of @workspace_sources or of a project's
        own workspace_sources repository (//tools/api:repositories.bzl).
      check: commands that check the files and fail on a finding.
      fix: commands that fix the files in place; empty if nothing can.
      tools: {placeholder: label} of the tools and config files the commands
        use as {placeholder} (the template's pinned tools: TOOLS in
        //tools/api:defs.bzl).
      visibility: of the test and the formatter; the root package declares
        them public.
    """
    _lint_settings(
        name = name + ".settings",
        type = name,
        srcs = srcs,
        check = check,
        fix = fix,
        tools = {label: placeholder for placeholder, label in tools.items()},
    )
    deps = [
        Label("//tools/lint:lint"),
        Label("@rules_python//python/runfiles"),
    ]
    settings = "_main/%s/%s.settings.lint.json" % (native.package_name(), name)
    for mode in ["check"] + (["fix"] if fix else []):
        main = "%s_%s.py" % (name, mode)
        write_file(
            name = main + ".gen",
            out = main,
            content = [
                "from tools.lint import lint",
                "",
                "lint.main(%r, %r)" % (settings, mode),
                "",
            ],
        )
        rule = py_test if mode == "check" else py_binary
        kwargs = {"size": "small"} if mode == "check" else {}
        rule(
            name = name if mode == "check" else name + ".format",
            srcs = [main],
            data = [":%s.settings" % name],
            main = main,
            visibility = visibility,
            deps = deps,
            **kwargs
        )
